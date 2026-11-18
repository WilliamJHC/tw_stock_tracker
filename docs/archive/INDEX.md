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
| [PLAN_2026-07-20_intraday_day_trading.md](PLAN_2026-07-20_intraday_day_trading.md) | 盤中 Day Trading ＋ 盤後技術分析開發計畫；其產物即 [dev_plan_intraday.md](dev_plan_intraday.md) |
| [PLAN_2026-07-23_docs_optimization.md](PLAN_2026-07-23_docs_optimization.md) | 檢討 stock_tracker 所有文件並提出的優化計畫 |
| [dev_plan_recommendations.md](dev_plan_recommendations.md) | 推薦股票／追蹤清單 UI 改版（Phase 0-4，2026-08-24 定案，全數完成並驗證，含 ADR 0008） |
| [dev_plan_data_integrity.md](dev_plan_data_integrity.md) | 資料正確性與管線可靠度修復（優先序 1-5，2026-09-09 開工，全數完成並驗證） |
| [optimization_plan.md](optimization_plan.md) | 機構投資人決策面板＋FinMind 籌碼資料擴充（歷史計畫書，多數 Phase 已實作） |
| [backtest_plan.md](backtest_plan.md) | venv 修復＋2 年回測資料庫＋Dashboard 建議（2026-07-27，已完成） |
| [mobile_snapshot_plan.md](mobile_snapshot_plan.md) | 手機獨立查看：雲端排程快照＋靜態頁（已實作上線） |
| [plan_adopt_requires_beating_active_2026-10.md](plan_adopt_requires_beating_active_2026-10.md) | 自動套用／rollback 另需「勝者平均報酬嚴格高於 active」（2026-10-09 已施工） |
| [plan_dsr_target_plateau_winner_2026-10.md](plan_dsr_target_plateau_winner_2026-10.md) | 權重掃描的 DSR 改對「高原勝者」計算（2026-10-04 已施工） |
| [martin_luk_expansion_plan_2026-10-20.md](martin_luk_expansion_plan_2026-10-20.md) | Luk 式擴充計畫：EP-TW 與緊縮突破皆未通過，方向 2026-10-24 結束 |
| [next_steps_2026-10-23.md](next_steps_2026-10-23.md) | 10/21–10/24 排程檢視與 Luk 方向收尾決定。**內含未開工想法**：專案改定位成「0050 定期投入＋監控工具」（定期投入紀錄、0050 vs 實際持有追蹤誤差、大跌提醒照計畫不動）；後續方向已改為 `docs/shadow_portfolio_spec_2026-11.md`，需要時另寫計畫 |
| [dev_plan_intraday.md](dev_plan_intraday.md) | 盤中 Day Trading 開發計畫（Phase 1–5 已部署並端到端驗證；`PLAN_2026-07-20_intraday_day_trading.md` 的產物，2026-11-18 歸檔） |
| [factor_round_preregistration_2026-10.md](factor_round_preregistration_2026-10.md) | 因子輪預先登記草案（2026-10-14，從未鎖定，之後沒有執行或放棄的記錄；2026-11-18 歸檔） |
