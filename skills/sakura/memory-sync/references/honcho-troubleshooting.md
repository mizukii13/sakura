# Honcho 疑難排解記錄

## 診斷範例（2026-06-08）

### 情境：確認 Honcho 設定是否正確

**步驟 1：找實際路徑**
```bash
echo $HERMES_HOME
# → /Users/dorayaki/.hermes/profiles/sakura
# 注意：HOME 被覆蓋為 HERMES_HOME/home，所以 ~ 展開不是預期的路徑
```

**步驟 2：讀取 honcho.json**
```bash
cat $HERMES_HOME/honcho.json
```

**步驟 3：確認 config.yaml 中的 honcho 設定**
```bash
grep -A 5 honcho $HERMES_HOME/config.yaml
```

**步驟 4：測試服務**
```bash
curl -s http://localhost:8000/health
```

**步驟 5：測試工具**
```
honcho_profile → 檢查 peer card
honcho_search(query="測試關鍵字") → 檢查是否有資料
```

### 發現的問題

1. **peerName 不一致**：3 個 host 中 2 個用 `shimaenaga`、1 個用 `dorayaki`
2. **過時 observation**：`User does not want me to use emoji` — 已過時（現在只禁 😊😌）
3. **peer card 為空**：Dialectic 尚未建立，但 search 有資料

### path resolution 陷阱

當 `HOME` 被 Hermes 覆蓋時（`HOME=$HERMES_HOME/home`）：
- `~` 展開到 `$HERMES_HOME/home`，不是 `/Users/<user>`
- `find ~ -name "config.yaml"` 會搜錯地方
- 用 `$HERMES_HOME` 或絕對路徑 `/Users/<user>/.hermes/profiles/<profile>/`
