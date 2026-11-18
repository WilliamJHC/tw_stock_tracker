# 歸檔計畫索引

> ⚠️ **本資料夾僅供歷史參考，內容不再維護。**
> 這些是各次 session 的**當時**計畫快照，不是待辦清單。文中的「現況」「行號」「尚未實作」等敘述都停在撰寫當天，多數項目早已完成或被後續計畫取代。實際完成度以 `git log` 與 `pytest tests\ -q` 為準。
> 現行計畫在上一層的 [../https-finlab-finance-blog-python-get-tai-memoized-lighthouse.md](../https-finlab-finance-blog-python-get-tai-memoized-lighthouse.md)（原本連到的 `backtest_plan.md` 已完成並歸檔進本資料夾：[backtest_plan.md](backtest_plan.md)）。

這些檔案於 2026-07-27 從 `~/.claude/plans/` 集中搬入（原檔名為自動產生的隨機字串，已依日期與主題重新命名）。

| 檔案 | 內容 |
|---|---|
| [PLAN_2026-07-08_mobile_lan_access.md](PLAN_2026-07-08_mobile_lan_access.md) | v2.1 手機支援：同網段存取 ＋ 完整功能 RWD |
| [PLAN_2026-07-14_mobile_standalone_planning.md](PLAN_2026-07-14_mobile_standalone_planning.md) | 手機**完全獨立**查看（PC 關機也能看）的計畫書撰寫計畫；其產物即 [mobile_snapshot_plan.md](mobile_snapshot_plan.md) |
| [PLAN_2026-07-20_intraday_day_trading_draft.md](PLAN_2026-07-20_intraday_day_trading_draft.md) | 盤中 day trading 資料源擴充的前置研究草稿（含 IBKR／Binance 免費選項比較，來源附官方文件 URL） |
| [PLAN_2026-07-20_intraday_day_trading.md](PLAN_2026-07-20_intraday_day_trading.md) | 盤中 Day Trading ＋ 盤後技術分析開發計畫；其產物即 [../dev_plan_intraday.md](../dev_plan_intraday.md) |
| [PLAN_2026-07-23_docs_optimization.md](PLAN_2026-07-23_docs_optimization.md) | 檢討 stock_tracker 所有文件並提出的優化計畫 |
| [dev_plan_recommendations.md](dev_plan_recommendations.md) | 推薦股票／追蹤清單 UI 改版（Phase 0-4，2026-08-24 定案，全數完成並驗證，含 ADR 0008） |
| [dev_plan_data_integrity.md](dev_plan_data_integrity.md) | 資料正確性與管線可靠度修復（優先序 1-5，2026-09-09 開工，全數完成並驗證） |
| [optimization_plan.md](optimization_plan.md) | 機構投資人決策面板＋FinMind 籌碼資料擴充（歷史計畫書，多數 Phase 已實作） |
| [backtest_plan.md](backtest_plan.md) | venv 修復＋2 年回測資料庫＋Dashboard 建議（2026-07-27，已完成） |
| [mobile_snapshot_plan.md](mobile_snapshot_plan.md) | 手機獨立查看：雲端排程快照＋靜態頁（已實作上線） |
