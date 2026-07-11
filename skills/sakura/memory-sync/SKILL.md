---
name: memory-sync
description: 診斷與管理 Honcho 記憶系統的設定、資料流與疑難排解。當需要確認 Honcho 狀態、清理過時 observations、或排查記憶相關問題時使用。
tags: [honcho, memory, diagnostics, config]
---

# Memory Sync — Honcho 診斷與管理

Honcho 是 Hermes 的外部語義記憶服務，與本地 `memory.md` 互補但獨立運作。

## 架構概覽

| 系統 | 儲存位置 | 管理工具 | 特性 |
|------|---------|---------|------|
| `memory.md` | `HERMES_HOME/memories/memory.md` | `memory` tool (add/replace/remove) | 結構化事實清單，每輪注入 prompt |
| Honcho | Postgres + Redis (localhost:8000) | `honcho_profile/search/context/reasoning/conclude` | 語義化對話上下文，可搜索歷史 |

## 設定檔位置

```
HERMES_HOME/honcho.json          # Honcho host 配置（主要）
HERMES_HOME/config.yaml          # honcho.timeout 等全域設定
```

> `HERMES_HOME` 通常是 `~/.hermes/profiles/<profile>/`，但 `HOME` 環境變數可能被覆蓋。
> 用 `echo $HERMES_HOME` 取得實際路徑，不要依賴 `~` 展開。

## honcho.json 結構

```json
{
  "baseUrl": "http://localhost:8000",
  "hosts": {
    "<host_key>": {
      "peerName": "用戶顯示名稱",
      "aiPeer": "sakura",
      "workspace": "sakura",
      "recallMode": "hybrid",       // hybrid | semantic | recent
      "writeFrequency": "async",    // async | sync
      "sessionStrategy": "per-session",
      "contextTokens": 6400,
      "dialecticCadence": 2,        // 每 N 輪觸發 dialectic
      "dialecticReasoningLevel": "high",  // minimal | low | medium | high | max
      "observationMode": "directional",
      "saveMessages": true,
      "enabled": true
    }
  }
}
```

### host_key 命名規則

- `hermes` — Telegram 群組等一般 host
- `hermes.<profile>` — 特定 profile 的 host（如 `hermes.sakura`）
- 確保同一用戶在不同 host 的 `peerName` 一致，否則 observations 會分散

## 診斷流程

### 1. 確認服務存活

```bash
curl -s http://localhost:8000/health
# 預期: {"status":"ok"}
```

### 2. 確認工具可用

呼叫 `honcho_profile` — 若回傳 `No profile facts available yet` 但非 error，代表工具正常、只是尚無資料。

### 3. 搜尋現有資料

```bash
honcho_search(query="<任何關鍵字>")
```

有結果 → 資料庫有東西。空結果 → 可能是新環境或 workspace/peerName 不匹配。

### 4. 檢查設定一致性

- `honcho.json` 中所有 host 的 `peerName` 是否一致？
- `aiPeer` 是否都指向正確的 profile？
- `workspace` 是否一致？

## 常見問題

| 症狀 | 可能原因 | 處理 |
|------|---------|------|
| `honcho_profile` 回傳空 | Dialectic 尚未建立 peer card | 正常，需要累積對話 |
| 搜尋找不到已知資料 | workspace/peerName 不匹配 | 檢查 honcho.json host 設定 |
| 舊資料殘留（過時的 observation） | 未清理 | 用 `honcho_search` 找到後手動處理 |
| 多個 host 用不同 peerName | 設定不一致 | 統一 honcho.json 中的 peerName |

## Pitfall：不要急著改 memory.md 的事實條目

用戶提到某個地點、環境、狀態，**不等於** permanent fact 已經改變。

**反面案例**：用戶說「我在北海道」→ 直接把 `User lives in Hong Kong` 改成 `User lives in Hokkaido` → 用戶只是去旅行。

**正確做法**：
1. 先確認是永久性變更還是暫時狀態（旅行、出差、搬家中）
2. 問一句「是在那邊常住了嗎？」或等用戶明確說「搬過去了」再改
3. memory.md 的事實條目（居住地、設備、職業）是 **硬編碼**，每輪注入 prompt，影響所有後續對話。錯誤覆蓋 = 持續污染
4. Honcho 的 dialectic 是軟推斷，不會覆蓋 memory.md。兩者衝突時 memory.md 贏——所以 memory.md 的正確性更關鍵

**規則**：事實條目的 replace 操作，需要用戶明確確認或有 unambiguous 語句（「我搬到…」「我現在住在…」）。旅行/出差/暫時狀態不觸發 replace。

## 參考文件

- `references/honcho-troubleshooting.md` — 實際診斷案例與 path resolution 陷阱

## 注意事項

- Honcho 和 memory.md **不會自動同步**，需分別管理
- `honcho_conclude` 會寫入新的 peer fact，用於建立用戶畫像
- `dialecticReasoningLevel` 影響回答品質與 token 消耗，`high` 是平衡點
- `sessionStrategy: per-session` 意味著每個 session 獨立，跨 session 回溯靠 search
