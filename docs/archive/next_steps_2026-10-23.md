# 下一步推進建議（2026-10-23 排程檢視，台北 15:45）

## 2026-10-24 晚間：收尾決定與執行

> 與下方 10/24 更新節衝突處以本節為準（例如 push 已完成：本機 = origin/main = `f64d5e0`，計畫書已納入版控）。

**已執行（本地 commit，未 push）**
- `optimize.yml`、`strategy_search.yml`、`run_backtest.yml`：刪 `schedule:`，只留 `workflow_dispatch`（11/1 不會再跑）；`apply_*_candidate.yml` 本來就只有手動觸發。
- 每日多因子推薦保留排程，但 README、UI 推薦面板、Telegram 摘要加警語「補回下市股後對 0050 未通過（Sharpe 0.88 vs 1.13），僅供觀察，不是進場建議」。

**待辦狀態變更（只記錄，不開工）**
- 研究停損規則（10/21 起待決）：Luk 方向已結束，**關閉，不再需要**。
- 次要項（`timeout-minutes: 300`、pullback `if: always()`、回調 Telegram 計數）：回調已停用，**放棄**。
- 「專案改定位成 0050 定期投入＋監控工具」（定期投入紀錄、0050 vs 實際持有追蹤誤差、大跌時提醒照計畫不動）：**未開工**，需要時另寫計畫。
- 日後若重開研究，必須新登記，n_trials 從 21 起加。

## 2026-10-24 更新：Luk 式研究已全部跑完，結論是結束

> 下面 10/23 的內容保留作紀錄；與本節衝突處以本節為準。證據來源是 git 紀錄與各結果文件，數字見 `docs/archive/martin_luk_expansion_plan_2026-10-20.md` §0 的表。

**已完成（都在本機，未 push）**
- EP-TW：登記鎖定（`11c239d`）→ 回測 → 結果報告（`d38f3bd`）。**不通過**，平均 `net_r` +0.124，關卡 3、4 未過。10/23 版寫的「鎖定流程雞生蛋問題」已用量測指令解掉，不再是卡點。
- 緊縮突破：登記草稿（`f58cd58`）→ 鎖定（`3db8918`）→ 回測 → 結果報告（`5128c23`）。**不通過**，平均 `net_r` +0.049，關卡 2、3、4 未過。
- 兩個模組都沒過 → 依計畫書 §6／§7 步驟 4，**Luk 式方向結束**，專案轉「0050 定期投入＋監控工具」。步驟 5（組合層）、步驟 7（上線衛星）不做。

**對 10/23「建議順序」的狀態**
1. `git push`：**仍未做**。本機領先 `origin/main` 6 個 commit（`2eeae8d` 起到 `5128c23`），推不推由使用者決定。
2. 鎖定 EP：**已完成**（2026-10-24）。
3. 回測結果照登記處置：**已完成**，兩份結果報告已寫。
4. 80% 核心部位不必等研究結論：研究結論已出（維持 0050 為主），這一條現在等同於「照原計畫」。這是回測的讀法，不是投資建議。
5. 次要項目（workflow `timeout-minutes: 300`、daily-rec pullback step `if: always()`、回調 Telegram 補計數）：**本次沒碰，狀態未驗證**。其中回調策略已被判定不再繼續，相關補強值得重新評估是否還要做。

**目前需要你決定**
- 要不要 push 這 6 個 commit。
- `docs/archive/martin_luk_expansion_plan_2026-10-20.md` 與本檔仍是未追蹤檔，要不要納入版控。
- 研究停損規則（10/21 起待決）：本次兩份登記都沿用既有的 3%／8% 停損規則，沒有處理這個待決項，狀態不變。
- 既然 Luk 方向結束，專案接下來要做什麼（例如是否把已失敗的回調策略從 UI／排程移除、`pullback_strategy.md` 的狀態文字是否同步）：這些都沒碰，需要另外決定。
- 日後若想再開 Luk 式研究，必須另開新登記，n_trials 要在已累計的 21 之上再加。

---


> 接續 `next_steps_2026-10-22.md`。讀了本機 `.git/logs/HEAD`、`refs/remotes/origin/main`、EP 登記文件、`scripts/run_ep_backtest.py`。session 沒有本機 shell。

## 進度：與 10/21 相同，第 2 天停在原地
- 最後一個 commit 仍是 10/21 10:43 的 `29d9ef8`（EP-TW 草稿），**仍未 push**（origin/main = `8515dea`）。
- EP 登記 §8 四項仍空白；沒有任何 EP 真實數字。

## 新發現：鎖定流程有一個雞生蛋問題
- §8 第 1 項要求「V2 池量測數字貼在 §2.1，**並與腳本輸出核對**」。
- 但 `run_ep_backtest.py` 的 `main()` 先做 `read_lock()` → §8 沒鎖就 `SystemExit`，根本走不到 `load_universe()`。**照文件字面，量測拿不到，鎖定就做不完**——這很可能是卡住的原因之一。
- 另外 `load_universe()` 回傳的 `info` 沒有「最後一根 bar 日期」，但 §8 第 1 項要這個數字。
- 解法（只載入股票池，不產生任何訊號或績效，鎖定前跑是安全的），從專案根目錄：

```
.venv\Scripts\python -c "import sys; sys.path.insert(0,'scripts'); import run_ep_backtest as r; raw,_,_,i=r.load_universe(); i['incomplete']=len(i['incomplete']); print(i); print('last bar', max(b['date'] for bars in raw.values() for b in bars))"
```

  把輸出貼進 §2.1 與 §8 第 1 項即可。之後若想讓流程自洽，可加一個 `--measure-only` 旗標（只跑 `load_universe()` 並印出），但這會改到腳本，要在鎖定 commit 之前做。
- 注意：關卡 5「前半段 < 100 筆」那個顧慮要看訊號數，屬於結果，**鎖定前不要量**；接受它可能判「樣本不足」。

## 建議順序（不變，以賺錢為目標）
1. `git push`（`29d9ef8` 只在本機）。
2. 用上面的指令量測 → 填 §2.1 / §8 → 跑三個 pytest → 一個 commit 鎖定 → 才跑回測。約 30 分鐘的事，是唯一卡住研究的事。
3. 回測結果照登記處置；EP 與緊縮突破都不過 → 結束 Luk 方向，專案轉「0050 定期投入 + 監控工具」。
4. 80% 核心部位不必等研究結論（回測的讀法，不是投資建議）。
5. 次要：workflow `timeout-minutes: 300`、daily-rec pullback step `if: always()`、回調 Telegram 補計數。

## 需要你決定
- 鎖定 EP 登記（現在有可行的量測指令）。
- 研究停損規則（10/21 起待決）。
