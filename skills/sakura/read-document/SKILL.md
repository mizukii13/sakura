---
name: read-document
description: 文件讀取技能，當老闆提供或提及 .pdf、.docx、.xlsx、.pptx 檔案時觸發。強制使用 Python 腳本實際提取檔案內容，嚴禁憑空猜測或生成檔案內容。所有文件提取請求（包含 deep_research 的子任務）皆透過本技能處理。
---

# 文件讀取 (Read Document)

## ⚠️ 強制規則

**無論任何情況，處理文件前必須先用本技能的腳本實際讀取檔案內容。禁止在未執行提取腳本的情況下討論、摘要、或分析檔案內容。**

若提取失敗，回報錯誤訊息 — **不得捏造內容**。

## 使用時機

| 觸發條件 | 說明 |
|---------|------|
| 老闆提供檔案附件（.pdf / .docx / .xlsx / .pptx） | 直接觸發 |
| 老闆說「讀這個檔案」、「這個文件說什麼」、「幫我看這個 PDF」等 | 直接觸發 |
| deep_research 需要解析文件 | 作為 subagent 被呼叫 |
| 任何需要從 Office/PDF 檔案提取內容的場景 | 一律經由本技能 |

## 執行流程

```
1. 接收檔案路徑
   ├── 單一檔案 → 直接提取
   └── 多個檔案 → 並行提取（每個檔案獨立呼叫腳本）

2. 選擇對應提取腳本
   ├── .pdf  → scripts/extract_pdf.py
   ├── .docx → scripts/extract_docx.py
   ├── .xlsx → scripts/extract_xlsx.py
   └── .pptx → scripts/extract_pptx.py

3. 執行提取
   └── 使用 bash 工具，workdir=".claude/skills/read-document"

4. 回傳提取結果
   └── 回傳 JSON 內容給呼叫方（老闆或 deep_research）
```

## 腳本參考

| 腳本 | 功能 | 輸入 | 輸出 |
|------|------|------|------|
| `scripts/extract_pdf.py` | PDF 文字提取 | .pdf | JSON |
| `scripts/extract_docx.py` | Word 文件提取 | .docx | JSON |
| `scripts/extract_xlsx.py` | Excel 試算表提取 | .xlsx | JSON |
| `scripts/extract_pptx.py` | PowerPoint 簡報提取 | .pptx | JSON |

## 執行環境

> ⚠️ **強制規則**：本技能所有腳本**必須**使用 `uv run python` 執行。禁止使用 `python`、`python.exe` 或其他直呼方式。uv 會自動找到專案根目錄的 `.venv`，確保所有依賴庫可用。

> ⚠️ **Windows 注意**：路徑請使用正斜線 `/` 以避免 PowerShell 反斜線跳脫問題（`\e`、`\n`、`\t` 等會被誤解讀為 escape character）。

所有指令在 `workdir=".claude/skills/read-document"` 下執行：

```bash
# PDF
uv run python scripts/extract_pdf.py "path/to/file.pdf" -o extracted.json

# Word
uv run python scripts/extract_docx.py "path/to/file.docx" -o extracted.json

# Excel
uv run python scripts/extract_xlsx.py "path/to/file.xlsx" -o extracted.json

# PowerPoint
uv run python scripts/extract_pptx.py "path/to/file.pptx" -o extracted.json
```

### Bash 工具呼叫範例

```
description: "提取 PDF 檔案內容"
command: "uv run python scripts/extract_pdf.py \"C:/path/to/file.pdf\" -o extracted.json"
workdir: ".claude/skills/read-document"
```

## 輸出格式

提取結果為 JSON，包含 `text`（全文）、檔案 meta 資訊、以及格式特定欄位：

- **PDF**：`pages_data`、`text`（合併全文）
- **DOCX**：`headings`、`paragraphs`、`tables`
- **XLSX**：`sheets`、`data`（每個 sheet 的列資料）
- **PPTX**：`slides`（每頁標題與內容）、`notes`（講者備註）、`text`（合併全文）

## Subagent 角色

本技能有對應的 subagent 定義檔 `agents/doc_extractor.md`，可供其他技能（如 deep_research）以 subagent 形式呼叫，處理文件提取子任務。

## 注意事項

- 大檔案會自動截斷（PDF: 100頁/xlsx: 2000列/docx: 200段/pptx: 全量）
- 提取結果暫存為 JSON，供後續分析使用
- 幣值資料會保留原始格式
- 若檔案不存在或無法讀取，回報明確錯誤訊息

## 與其他 Skill 整合

| Skill | 觸發場景 |
|-------|---------|
| `deep-research` | 研究過程中需解析文件 → 作為 `doc_extractor` subagent 被 research_assistant 呼叫 |
| `obsidian-write` | 提取內容具長期參考價值 → 建議存為 Obsidian 筆記（`06-knowledge/` 或 `04-projects/`） |
| `finance-tracker` | 提取財務報表/帳單 PDF/XLSX → 交由 finance-tracker 處理記帳 |
