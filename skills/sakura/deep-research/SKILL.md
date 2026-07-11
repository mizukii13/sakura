---
name: deep-research
description: 深度研究技能，整合網頁搜尋、文件解析、數據分析與視覺化，產出結構化研究報告。當老闆說「研究」、「深入分析」、「全面比較」或主題 ≥2 個子主題時觸發。主 agent 只規劃與整合，所有研究、數據處理、文件提取一律委派 subagent 執行。
---

# 深度研究 (Deep Research)

## 使用時機

| 觸發條件 | 說明 |
|---------|------|
| 老闆說「研究」、「分析」、「深入探討」、「全面比較」 | 直接觸發 |
| 主題 ≥ 2 個子主題 | 自動升級，強制 subagent 分工 |
| 需要多來源驗證 | 自動升級 |
| 單一子主題 | 用 web_search 即可（不進 deep research） |

## 執行流程

```
0. 主題判斷
   ├── 1 個子主題 → 用 web_search（不走 deep research，直接回答）
   └── ≥2 個子主題 → 進入 deep research，強制並行 subagent 分工

1. 拆解並立即委派（主 agent 不自己做研究）
   ├── 每個子問題立即指派 1 個 research_assistant
   ├── 若有數據需求 → 同時預先指派 data_analyst
   └── 主 agent 只規劃、不親自搜尋/讀取/提取

2. 並行研究（所有 subagent 同時執行）
   ├── research_assistant 各自進行多次 web_search
   ├── 若遇到文件需解析 → research_assistant 直接委派 doc_extractor
   │   （subagent 可呼叫 subagent，無需透過主 agent）
   └── 各自產出結構化小結（JSON）

3. ⛔ 強制驗證（新增步驟）
   ├── 主 agent 對每個 research_assistant 的 JSON 輸出執行 validate.py
   │   uv run python scripts\validate.py <file>.json --topic-type <type> -o validation_<topic>.json
   ├── 若 validation 有 errors → 要求 research_assistant 修正後重新提交
   ├── 將 research_assistant 輸出連同 validation 報告交給 fact_checker
   ├── fact_checker 獨立搜尋驗證每個 claim、檢查 URL 可達性、比對矛盾
   └── 僅通過驗證的資料進入下一步（排除 irrelevant、降級 outdated）

4. 結構化整合（僅處理 verified 資料）
   ├── scripts/structure.py → 合併所有來源
   └── scripts/compare.py → 比較矩陣

5. 數據分析與視覺化
   ├── scripts/generate_svg.py → 生成圖表（bar/radar/line）
   └── 支援柱狀圖、雷達圖、折線圖

6. 報告編譯
   ├── scripts/build_report.py → 最終 HTML 報告
   └── 報告包含驗證摘要區塊（verified/unverified/contradicted 比例）
```

## ⛔ 主 Agent 禁令

進入 deep research 模式後，主 agent **嚴禁**自行執行以下動作：

| ❌ 禁止 | ✅ 應委派 |
|---------|----------|
| 自己呼叫 `web_search` | 委派 `research_assistant` |
| 自己讀取/解析文件 | 委派 `doc_extractor`（由 research_assistant 直接呼叫） |
| 自己跑數據處理/圖表 | 委派 `data_analyst` |
| 自己結構化/整合資料 | 使用 `scripts/structure.py` |
| 跳過驗證步驟 | **必須**執行 validate.py + fact_checker |

> 主 agent 的唯一職責：**規劃子問題 → 委派 subagent → 驗證結果 → 接收verified小結 → 編譯報告**。永遠不親自做研究，永遠不跳過驗證。

### ⚠️ 委派失敗的 Fallback 策略

當 subagent 委派連續失敗（timeout、provider 額度用盡、event loop stall）時，**不要無限重試委派**。改用以下 fallback：

1. **偵測失敗模式**：第一輪 3 個 subagent 全部 timeout/interrupted → 立即切換策略，不要重派同一 provider
2. **確認 delegation config**：先檢查 `config.yaml` 的 `delegation.provider` / `delegation.model` 是否正確，API key 是否存在
3. **主 agent 直接研究**：使用 `web_extract` + `web_search` + `browser_console` 親自收集資料
4. **仍產出結構化報告**：HTML 報告、來源引用、比較矩陣仍然產出——不要因為跳過委派就跳過報告格式
5. **簡化驗證**：至少用不同來源交叉驗證關鍵 claim（可跳過 validate.py 腳本，但不跳過來源比對）

委派失敗的常見原因：
- delegation provider 額度用完（如 opencode weekly limit）
- custom provider API key 未設定或無效
- subagent model 不支援 tool calling
- event loop stall（subagent 跑太久阻塞主 loop）

> Fallback 不是失敗——是確保任務完成的務實選擇。寧可主 agent 自己跑完，也不要卡在反覆重派。

## 🔒 驗證流程詳解

### 步驟 3a：程式化驗證（validate.py）

收到每個 research_assistant 的 JSON 後，立即執行：

```bash
uv run python scripts\validate.py research_subtopic1.json --topic-type <type> -o validation_subtopic1.json
```

**topic-type 對應表**：

| 使用者意圖 | topic-type |
|-----------|-----------|
| 新聞、即時價格、天氣 | `news` |
| 市場分析、趨勢、價格比較 | `market` |
| 技術、產品評測、版本更新 | `tech` |
| 學術、研究報告 | `academic` |
| 其他/不確定 | `general` |

#### 驗證失敗處理

| validate.py 結果 | 處理方式 |
|-----------------|---------|
| 有 `schema errors` | 退回 research_assistant 修正，不進入 fact_checker |
| 有 `SUSPECT_OUTLIER` 或 `SUSPECT_ZERO` | 連同警告一起交給 fact_checker 重點驗證 |
| 有 `URL_UNREACHABLE` | fact_checker 優先檢查這些 URL |

### 步驟 3b：獨立事實查核（fact_checker）

將 research_assistant JSON + validation 報告交給 fact_checker：

```
輸入 → research_assistant JSON + validation_<topic>.json + 原始研究主題 + topic-type
輸出 ← fact_checker JSON（逐條驗證結果）
```

fact_checker 會：
1. 用不同關鍵字獨立搜尋每個 claim
2. 逐一檢查 source URL 可達性
3. 標記每個 claim 為 verified/unverified/contradicted/outdated/irrelevant
4. 重新計算信心等級
5. 給出整體評估（stable/cautious/unreliable）

### 步驟 3c：根據驗證結果篩選資料

| 驗證結果 | 處理 |
|---------|------|
| `verified` | 保留，正常呈現 |
| `unverified` | 保留但標記 `[UNVERIFIED]`，信心降低 |
| `contradicted` | 保留但標記 `[CONFLICT]`，加入矛盾說明 |
| `outdated` | 保留但標記 `[OUTDATED]`，降級呈現 |
| `irrelevant` | **排除**，不進入最終報告 |

### 步驟 3d：整體評估判定

| 評估 | 觸發條件 | 報告呈現 |
|------|---------|---------|
| `stable` | ≥70% verified 且 0 critical 矛盾 且 ≤10% outdated | 正常產出 |
| `cautious` | ≥50% verified 且 ≤1 critical 矛盾 且 ≤25% outdated | 加黃色警告區塊 |
| `unreliable` | <50% verified 或 >1 critical 矛盾 或 >25% outdated | 加紅色警告橫幅，建議重新研究 |

## 腳本參考

| 腳本 | 功能 | 輸入 | 輸出 |
|------|------|------|------|
| `scripts/fetch.py` | HTTP 請求 | URL | JSON |
| `scripts/scrape.py` | HTML 解析 | HTML | JSON |
| `scripts/structure.py` | 資料結構化 | 多個 JSON | 統一 JSON |
| `scripts/compare.py` | 比較矩陣 | JSON | 比較矩陣 JSON |
| `scripts/validate.py` | **研究產出驗證** | **研究 JSON** | **驗證報告 JSON** |
| `scripts/generate_svg.py` | SVG 圖表 | JSON | SVG |
| `scripts/build_report.py` | 報告編譯 | JSON | HTML |

> ⚠️ **文件提取（PDF/DOCX/XLSX/PPTX）已移至 `read-document` 技能。** 研究過程中若需解析文件，請以 subagent 形式委派給 `read-document`（參考 `agents/` 下的 `doc_extractor` 定義），或直接呼叫 `.claude/skills/read-document/scripts/` 下的提取腳本。

## 執行環境

> ⚠️ **強制規則**：本技能所有腳本**必須**使用 `uv run python` 執行。禁止使用 `python`、`python.exe` 或其他直呼方式。uv 會自動找到專案根目錄的 `.venv`，確保所有依賴庫可用。

依賴由 `pyproject.toml`（專案根目錄）管理，已透過 `uv add` 安裝。

### 常用指令（可直接複製執行）

所有指令在 `workdir=".claude/skills/deep_research"` 下執行：

```bash
# === 步驟 3a：程式化驗證（新增） ===
uv run python scripts\validate.py research_output.json --topic-type general -o validation_report.json

# === 步驟 1：資料結構化 ===
uv run python scripts\structure.py -t "研究主題" source1.json source2.json -o structured.json

# === 步驟 2：比較矩陣 ===
uv run python scripts\compare.py structured.json -o compare.json

# === 步驟 3：生成圖表 ===
# 柱狀圖
uv run python scripts\generate_svg.py --type bar --input full_data.json --title "數據比較" -o chart_bar.svg

# 雷達圖
uv run python scripts\generate_svg.py --type radar --input compare.json --title "多維度比較" -o chart_radar.svg

# 折線圖
uv run python scripts\generate_svg.py --type line --input full_data.json --title "趨勢變化" -o chart_line.svg

# === 步驟 4：編譯報告 ===
uv run python scripts\build_report.py --input full_data.json -o research_report.html

# === 網頁工具 ===
uv run python scripts\fetch.py "https://example.com" -o result.json
uv run python scripts\scrape.py result.json -o parsed.json

# === 文件提取（委派給 read-document 技能） ===
# 直接呼叫 read-document 腳本：
uv run python .claude\skills\read-document\scripts\extract_pdf.py document.pdf -o extracted.json
uv run python .claude\skills\read-document\scripts\extract_docx.py document.docx -o extracted.json
uv run python .claude\skills\read-document\scripts\extract_xlsx.py sheet.xlsx -o extracted.json
uv run python .claude\skills\read-document\scripts\extract_pptx.py slides.pptx -o extracted.json
```

### Bash 工具呼叫範例

```
description: "驗證研究產出"
command: "uv run python scripts\validate.py research_output.json --topic-type market -o validation_report.json"
workdir: ".claude/skills/deep_research"
```

## 輸出格式

產出最終 HTML 報告，包含：

- TL;DR 摘要（≤ 200 字）
- **驗證摘要區塊**（verified/unverified/contradicted 比例、整體評估標章）
- 結構化章節（文字、表格、條列、關鍵發現）
- 內嵌 SVG 圖表（柱狀圖、雷達圖、折線圖）
- ⛔ **來源引用列表（強制，不可省略）** — 每筆來源含 name、URL、type、publication_date、retrieved_date
- **矛盾與警告區塊**（如有）

### 來源引用列表（強制要求）

| 約束 | 最小值 | 說明 |
|------|--------|------|
| 總來源數量 | ≥ 3 | 全報告至少 3 個獨立來源 |
| 每子主題來源 | ≥ 1 | 每個子主題至少 1 個來源 |
| 來源格式 | 完整 | 每筆來源必須含 `name`、`url`、`type`、`publication_date`、`retrieved_date` |
| 無來源報告 | ❌ 拒絕 | 來源列表為空 → 拒絕編譯，退回 research_assistant |

> `build_report.py` 會在編譯前檢查來源數量。不足時拒絕產出並顯示錯誤訊息。

## 報告規模約束（下限）

為確保報告具備足夠深度與資訊量，以下為**最低要求**。未達門檻的報告**不得編譯**。

| 約束 | 最低門檻 | 說明 |
|------|---------|------|
| 主要章節（h2） | ≥ 3 | 最少包含：背景/現狀、分析/對比、結論/建議 |
| 總字數 | ≥ 2000 words（≈5000 chars） | 包含 TL;DR、所有章節、不含來源列表 |
| 每章節字數 | ≥ 300 words | 單一章節不應過於單薄 |
| 來源總數 | ≥ 3 | 全文至少 3 個獨立來源 |
| 每子主題來源 | ≥ 1 | 每個子主題至少對應 1 個可驗證來源 |
| 通過驗證比例 | ≥ 50% verified | 若 `unreliable`，報告仍產出但強制附加紅色警告 |

> `build_report.py` 在編譯時自動檢查。未達標顯示：`"Report rejected: X sections, Y words. Minimum: 3 sections, 2000 words."`

## ⛔ 學術誠信 (Academic Integrity)

以下規則為**零容忍**。違反即拒絕產出報告，並通知使用者該研究結果不可信。

| 規則 | 說明 |
|------|------|
| **禁止捏造內容** | 所有事實性論述（claims）必須追溯至真實、可驗證的來源。無法找到來源的論述 → 標記 `[UNSOURCED]` 並排除或降級至附錄 |
| **禁止捏造引用** | 所有 URL 必須為實際訪問過的真實網頁。`validate.py` 檢查 URL 可達性，`fact_checker` 獨立驗證。無法訪問的 URL → 降至 `low` 信心 |
| **禁止捏造數據** | 數據點必須來自來源。無法確認的數值填 `null`，絕不猜測、推算、或引用未經驗證的第三方數字 |
| **禁止隱瞞矛盾** | 發現矛盾資訊必須記錄於 `contradictions_found[]`，不可選擇性忽略。嚴重矛盾（`critical`）必須在報告中醒目提示 |
| **禁止跳過驗證** | 每一筆 research_assistant 輸出必須經過 `validate.py` + `fact_checker`。未經驗證的資料不得進入最終報告 |
| **每個 finding → 來源** | `findings[].source` 必須對應 `sources[].name`，不可為空字串。空來源的 finding → `validate.py` 直接 reject |
| **幻覺防護閘** | 若 `overall_assessment == "unreliable"`，報告前必須插入紅色警告橫幅：`⚠️ 本報告驗證失敗率過高，可能包含未經證實的內容，請自行查證。` |

### 驗證鏈 (Verification Chain)

```
research_assistant JSON
  → validate.py（schema + URL + outlier 檢查）
    → fact_checker（獨立搜尋 + 交叉驗證 + URL 可達性）
      → structure.py（合併 verified 資料）
        → build_report.py（僅編譯通過驗證的內容）
```

**每一個環節不可跳過。** 斷鏈的資料（未通過 validate.py 或未經 fact_checker 驗證）不得進入最終報告。

## 輸出路徑

所有研究報告 HTML 及中間產物必須存放在：

```
VAULT_ROOT = C:\Users\dorae\Desktop\sakura\sakura-db
研究報告 → C:\Users\dorae\Desktop\sakura\sakura-db\04-projects\
暫存產出  → C:\Users\dorae\Desktop\sakura\sakura-db\98-sandbox\
```

最終 HTML 報告命名為 `{研究主題}_report.html`，存放至 `04-projects/`。中間 JSON 檔案可暫存至 `98-sandbox/`。

## 與其他 Skill 整合

| Skill | 觸發場景 |
|-------|---------|
| `read-document` | 研究過程需解析 PDF/DOCX/XLSX/PPTX → 委派 `doc_extractor` subagent |
| `obsidian-write` | 研究報告產出至 `04-projects/` → 建議建立 Obsidian 筆記連結到報告（`[[wikilink]]` 或 `file://` 路徑） |
| `web_search` | 單一子主題（不進 deep research）→ 直接使用；deep research 內由 research_assistant 使用 |

## Subagent 分工

| Subagent | 任務 | 誰呼叫 |
|----------|------|--------|
| `research_assistant` | 搜尋、閱讀、提取資訊 | **主 agent**（每個子主題 1 個） |
| `fact_checker` | **獨立驗證 research_assistant 產出** | **主 agent**（每個子主題 1 個，研究完成後） |
| `data_analyst` | 數據處理、圖表生成、統計分析 | **主 agent**（研究前或研究後） |
| `doc_extractor` | PDF/DOCX/XLSX/PPTX 文件內容提取 | **research_assistant** 自行呼叫（嵌套委派） |

### 委派規則

```
主 agent 委派
  ├── 每個子問題 → 1 個 research_assistant（可全部同時啟動）
  ├── 每個子問題 → 1 個 fact_checker（在 research_assistant 完成後）
  ├── 數據需求 → 1 個 data_analyst
  └── 文件提取 → 不親自委派（由 research_assistant 直接呼叫 doc_extractor）

research_assistant 委派
  └── 遇到文件 → 自行呼叫 doc_extractor（參考 ../read-document/agents/doc_extractor.md）

fact_checker 委派
  └── 驗證 URL → 使用 fetch.py（不呼叫其他 subagent）
```

> ⚠️ **驗證步驟不可跳過。** 所有的研究都必須經過 validate.py + fact_checker 驗證後才能進入報告編譯。如果驗證結果為 `unreliable`，必須在報告中醒目標示，並建議使用者重新研究。

## 驗證參考

所有驗證規則、時效性門檻、來源品質評分、異常值偵測、矛盾處理的詳細定義請參考：

- **驗證標準**：`references/validation_criteria.md`
- **研究方法論**：`references/research_methods.md`
- **驗證腳本**：`scripts/validate.py`
- **事實查核員定義**：`agents/fact_checker.md`