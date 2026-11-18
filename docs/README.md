# docs/ 命名與放置規則

只放 `.md`／`.txt`（不放 `.py`）。已完成、被取代或僅供歷史參考的文件移到 `archive/`，並在 `archive/INDEX.md` 補一列。

## 檔名

| 種類 | 格式 | 例子 |
|---|---|---|
| 研究／實驗文件（有日期的紀錄） | `<主題>_<類型>_<YYYY-MM>.md`，底線分隔 | `ep_backtest_result_2026-10.md` |
| 長期有效的參考文件（會持續更新，不屬於某一天） | `<主題>.md`，不帶日期 | `lighthouse.md`、`pullback_strategy.md`、`spike_notes.md` |
| ADR | `NNNN-kebab-case.md`，編號不重複、不重用 | `adr/0008-recommendation-pipeline-user-facing-scope.md` |

- `<類型>` 建議用 `preregistration`（預先登記）、`result`（登記後的結果）、`plan`（計畫）、`report`（評估報告）、`spec`（規格）。既有的 `comparison`、`closeout` 等不強制改。
- 日期取文件撰寫月份。同一個月份內的先後順序由文件內容說明，不靠檔名。
- 改名或搬檔時，同一個 commit 內改寫所有引用，包含 `src/`、`scripts/`、`tests/`、`.github/workflows/` 的註解；註解裡被換行折斷的檔名也要找出來（用 `git grep` 搜檔名片段）。

## 其他

- 預先登記文件鎖定後內容不改，要改就另開一份登記。
- 狀態會變的文件（計畫、規格）檔頭要寫目前狀態，並在狀態改變時更新，否則歸檔。
