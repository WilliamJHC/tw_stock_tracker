# -*- coding: utf-8 -*-
"""Unit tests for optimize.py, all on hand-computed/synthetic fixtures --
no network, no DB. The exact walk-forward numbers docs/https-finlab-
finance-blog-python-get-tai-memoized-lighthouse.md Phase 5 cites
(exit_composite plateau -60~-30, OOS 294.5% vs 153.1%) were measured BEFORE
Phase 1's price-adjustment fix changed the underlying watchlist prices (see
Phase 3's commit message for the same before/after-Phase-1 baseline shift)
-- asserting those exact numbers here would be testing a stale snapshot,
not this module. These tests instead verify the FRAMEWORK's own logic
(convergence, purging, plateau detection, decision rules) on synthetic
data with a known-correct answer."""
import datetime as dt
import random

import pytest

import backtest as bt
import optimize as opt
import portfolio_backtest as pb


# --------------------------------------------------- purged walk-forward --

def test_purged_walk_forward_splits_anchored_grows_train_and_purges():
    folds = opt.purged_walk_forward_splits(600, n_folds=3, purge_bars=20, mode="anchored")
    assert len(folds) == 3
    for train_range, test_range in folds:
        assert train_range.start == 0  # anchored: train always starts at bar 0
        assert train_range.stop <= test_range.start - 20  # purge gap honored
    # train grows fold over fold
    assert folds[1][0].stop > folds[0][0].stop
    assert folds[2][0].stop > folds[1][0].stop
    # test ranges are contiguous and non-overlapping, covering the tail
    assert folds[0][1].stop == folds[1][1].start
    assert folds[1][1].stop == folds[2][1].start
    assert folds[2][1].stop == 600


def test_purged_walk_forward_splits_rolling_train_is_fixed_size_window():
    folds = opt.purged_walk_forward_splits(600, n_folds=3, purge_bars=20, mode="rolling")
    assert len(folds) == 3
    train_sizes = [train_range.stop - train_range.start for train_range, _ in folds]
    # rolling: each train window is (at most) one block wide, not growing
    # without bound like anchored's.
    assert max(train_sizes) <= 600 // 4 + 1


def test_purged_walk_forward_splits_too_little_history_returns_empty():
    assert opt.purged_walk_forward_splits(50, n_folds=4, purge_bars=120) == []


def test_purged_walk_forward_splits_purge_excludes_bars_a_trade_could_span():
    # A trade opened just before train_end could still be open past
    # test_start if the gap is smaller than purge_bars -- assert the gap
    # itself, not an indirect proxy.
    folds = opt.purged_walk_forward_splits(600, n_folds=3, purge_bars=50, mode="anchored")
    for train_range, test_range in folds:
        assert test_range.start - train_range.stop >= 50


# --------------------------------------------------------- search engine --

def test_coordinate_descent_finds_synthetic_optimum():
    # f(x, y) = -(x-5)^2 - (y-3)^2, maximized at (5, 3).
    def objective(params):
        return -((params["x"] - 5) ** 2) - ((params["y"] - 3) ** 2)

    grid = {"x": list(range(0, 11)), "y": list(range(0, 11))}
    best, trials = opt.coordinate_descent(objective, grid, init={"x": 0, "y": 0})
    assert best == {"x": 5, "y": 3}
    assert len(trials) > 1
    assert all("params" in t and "score" in t for t in trials)


def test_coordinate_descent_none_objective_never_wins():
    def objective(params):
        return None if params["x"] < 5 else float(params["x"])

    grid = {"x": [0, 1, 2, 3, 4, 5, 6]}
    best, trials = opt.coordinate_descent(objective, grid, init={"x": 0})
    assert best == {"x": 6}
    assert any(t["score"] is None for t in trials)  # the None trials were still recorded


def test_coordinate_descent_stops_early_with_no_improvement():
    def objective(params):
        return 0.0  # flat landscape -- first round should find no improvement anywhere

    grid = {"x": [1, 2, 3]}
    best, trials = opt.coordinate_descent(objective, grid, init={"x": 1}, max_rounds=50)
    assert best == {"x": 1}
    assert len(trials) == 1 + len(grid["x"]) - 1  # init + one round's worth, no further rounds


def test_random_restart_escapes_a_local_optimum():
    # Two peaks: a shallow local one near x=1, a taller global one near x=8.
    def objective(params):
        x = params["x"]
        return max(3 - abs(x - 1), 10 - abs(x - 8))

    grid = {"x": list(range(0, 12))}
    rng = random.Random(42)
    best, score, trials = opt.random_restart(objective, grid, n_restarts=8, rng=rng)
    assert best == {"x": 8}
    assert score == 10
    assert len(trials) > len(grid["x"])  # pooled across multiple restarts


# -------------------------------------------------------- plateau report --

def test_detect_plateau_finds_widest_flat_region():
    values = [-60, -50, -40, -30, -20, -10]
    scores = [290, 295, 300, 292, 150, 100]  # flat-ish -60..-30, then a cliff
    plateau = opt.detect_plateau(values, scores, tolerance_frac=0.1)
    assert plateau["range"] == (-60, -30)
    assert plateau["center"] == -45
    assert abs(plateau["width_frac"] - (30 / 50)) < 1e-9


def test_detect_plateau_ignores_none_scores():
    values = [1, 2, 3, 4]
    scores = [None, 10, 10, None]
    plateau = opt.detect_plateau(values, scores)
    assert plateau["range"] == (2, 3)


def test_detect_plateau_insufficient_data_returns_none():
    assert opt.detect_plateau([1], [10]) is None
    assert opt.detect_plateau([], []) is None


# ------------------------------------------------------- decision rules --

def test_evaluate_decision_accepts_when_all_rules_clear():
    plateau = {"width_frac": 0.5}
    decision = opt.evaluate_decision(plateau, pbo_value=0.2, dsr_value=0.99)
    assert decision == {"accept": True, "reasons": []}


def test_evaluate_decision_rejects_narrow_plateau():
    plateau = {"width_frac": 0.05}
    decision = opt.evaluate_decision(plateau, pbo_value=0.1, dsr_value=0.99)
    assert decision["accept"] is False
    assert any("plateau width" in r for r in decision["reasons"])


def test_evaluate_decision_rejects_high_pbo():
    plateau = {"width_frac": 0.5}
    decision = opt.evaluate_decision(plateau, pbo_value=0.6, dsr_value=0.99)
    assert decision["accept"] is False
    assert any("PBO" in r for r in decision["reasons"])


def test_evaluate_decision_rejects_low_dsr():
    plateau = {"width_frac": 0.5}
    decision = opt.evaluate_decision(plateau, pbo_value=0.1, dsr_value=0.5)
    assert decision["accept"] is False
    assert any("DSR" in r for r in decision["reasons"])


def test_evaluate_decision_none_plateau_rejects():
    decision = opt.evaluate_decision(None, pbo_value=None, dsr_value=None)
    assert decision["accept"] is False


# ---------------------------------- resolve_ranking_weights_action (6d) --
# Since 2026-10 a switch/rollback also needs the winner's mean OOS return to
# be strictly above "active"'s (docs/archive/plan_adopt_requires_beating_active_2026-10.md).

_ACCEPT = {"accept": True, "reasons": []}


def test_resolve_ranking_weights_action_keeps_when_rejected():
    decision = {"accept": False, "reasons": ["PBO too high"]}
    scores = {"active": 10.0, "ic_suggested": 50.0}
    assert opt.resolve_ranking_weights_action(decision, "ic_suggested", False, scores) == "keep"


def test_resolve_ranking_weights_action_keeps_when_active_wins():
    scores = {"active": 50.0, "previous": 10.0}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "active", True, scores) == "keep"


def test_resolve_ranking_weights_action_adopts_suggested_when_it_wins_and_beats_active():
    scores = {"active": 10.0, "ic_suggested": 12.0}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "ic_suggested", False, scores) == "adopt_suggested"


def test_resolve_ranking_weights_action_keeps_when_suggested_wins_folds_but_not_mean():
    # Passes every gate (accept=True) yet its average is lower -> no switch.
    scores = {"active": 12.0, "ic_suggested": 10.0}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "ic_suggested", False, scores) == "keep"


def test_resolve_ranking_weights_action_keeps_when_suggested_mean_equals_active():
    scores = {"active": 10.0, "ic_suggested": 10.0}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "ic_suggested", False, scores) == "keep"


def test_resolve_ranking_weights_action_rolls_back_when_previous_wins_and_beats_active():
    scores = {"active": 10.0, "previous": 12.0}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "previous", True, scores) == "rollback_to_previous"


def test_resolve_ranking_weights_action_keeps_when_previous_wins_folds_but_not_mean():
    scores = {"active": 12.0, "previous": 10.0}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "previous", True, scores) == "keep"
    scores = {"active": 10.0, "previous": 10.0}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "previous", True, scores) == "keep"


def test_resolve_ranking_weights_action_no_rollback_without_a_real_previous_candidate():
    # winner=="previous" should never happen when has_previous is False (it
    # wasn't even in the candidate pool that cycle) -- guard against it
    # anyway rather than trust the caller. A great "previous" score in the
    # dict must not matter either.
    scores = {"active": 10.0, "previous": 99.0}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "previous", False, scores) == "keep"


def test_resolve_ranking_weights_action_keeps_when_a_mean_is_none():
    # No evidence of improvement = no switch.
    assert opt.resolve_ranking_weights_action(
        _ACCEPT, "ic_suggested", False, {"active": 10.0, "ic_suggested": None}) == "keep"
    assert opt.resolve_ranking_weights_action(
        _ACCEPT, "previous", True, {"active": 10.0, "previous": None}) == "keep"


def test_resolve_ranking_weights_action_keeps_when_active_mean_is_none():
    # Defensive: the sweep's adoption_scores never contain None (a no-trade
    # fold counts as 0%), but if a caller passes one, no evidence -> keep.
    assert opt.resolve_ranking_weights_action(
        _ACCEPT, "ic_suggested", False, {"active": None, "ic_suggested": 50.0}) == "keep"
    assert opt.resolve_ranking_weights_action(
        _ACCEPT, "previous", True, {"active": None, "previous": 50.0}) == "keep"


def test_resolve_ranking_weights_action_keeps_when_winner_key_is_absent_from_scores():
    # Defensive: a missing key must read as "no evidence" -> keep, not KeyError.
    assert opt.resolve_ranking_weights_action(_ACCEPT, "ic_suggested", False, {"active": 10.0}) == "keep"
    assert opt.resolve_ranking_weights_action(_ACCEPT, "previous", True, {"active": 10.0}) == "keep"


def test_resolve_ranking_weights_action_compares_negative_means_correctly():
    # -5 > -10: a smaller loss still counts as beating active.
    assert opt.resolve_ranking_weights_action(
        _ACCEPT, "ic_suggested", False, {"active": -10.0, "ic_suggested": -5.0}) == "adopt_suggested"
    assert opt.resolve_ranking_weights_action(
        _ACCEPT, "ic_suggested", False, {"active": -5.0, "ic_suggested": -10.0}) == "keep"


# ------------------------------------------ sweep_param_walk_forward (e2e) --

def _synthetic_bars(n=600, seed=13, p0=60.0):
    rng = random.Random(seed)
    start = dt.date(2015, 1, 1)
    bars = []
    p = p0
    for i in range(n):
        p *= 1 + rng.uniform(-0.025, 0.028)
        d = (start + dt.timedelta(days=i)).isoformat()
        bars.append({"date": d, "o": p, "h": p * 1.01, "l": p * 0.99, "c": p,
                     "v": rng.randint(1000, 5000) * 1000})
    return bars


def test_sweep_param_walk_forward_shape_and_trial_accounting():
    bars = _synthetic_bars()
    candidates = [-60, -40, -20, -10]
    result = opt.sweep_param_walk_forward(
        bars, [], [], [], [], None,
        param_name="exit_composite", candidate_values=candidates,
        n_folds=3, purge_bars=20,
    )
    assert result is not None
    assert set(result) == {
        "param_name", "plateau", "point_best", "fold_argmax", "dsr", "pbo",
        "n_trials", "vs_buy_hold", "decision", "trials",
    }
    usable_folds = len(result["fold_argmax"])
    assert usable_folds > 0
    assert result["n_trials"] == usable_folds * len(candidates)
    assert len(result["trials"]) == result["n_trials"]
    assert all(t["value"] in candidates for t in result["trials"])
    assert all(f in candidates for f in result["fold_argmax"])
    assert set(result["decision"]) == {"accept", "reasons"}
    assert result["vs_buy_hold"]["buy_hold_return_pct"] is not None


def test_sweep_param_walk_forward_insufficient_history_returns_none():
    bars = _synthetic_bars(n=50)
    result = opt.sweep_param_walk_forward(
        bars, [], [], [], [], None,
        param_name="exit_composite", candidate_values=[-40, -10],
        n_folds=4, purge_bars=120,  # default purge_bars, way more than 50 bars can support
    )
    assert result is None


def test_sweep_param_walk_forward_respects_base_params_override():
    bars = _synthetic_bars(seed=7)
    captured = []
    orig_simulate = bt.simulate

    def spy(score_rows, bars_, params=None, bar_index=None):
        captured.append(dict(params or {}))
        return orig_simulate(score_rows, bars_, params=params, bar_index=bar_index)

    import unittest.mock as mock
    with mock.patch("optimize.bt.simulate", side_effect=spy):
        opt.sweep_param_walk_forward(
            bars, [], [], [], [], None,
            param_name="exit_composite", candidate_values=[-40, -10],
            base_params={"max_hold_days": 30}, n_folds=2, purge_bars=20,
        )
    assert captured  # at least one call happened
    assert all(p.get("max_hold_days") == 30 for p in captured)


def test_sweep_param_walk_forward_bounds_simulate_to_each_folds_test_range():
    """A position still open when a fold's score rows run out must be
    force-closed within that fold's own bars, not against the full (many
    years later) `bars` array -- otherwise total_return leaks future price
    action from outside the fold. Regression test: bt.simulate() used to
    receive the full, unsliced `bars` for every fold."""
    bars = _synthetic_bars(n=600, seed=7)
    candidate_values = [-40, -10]
    folds = opt.purged_walk_forward_splits(len(bars), n_folds=3, purge_bars=20, mode="anchored")
    assert len(folds) > 1  # need at least one non-final fold to prove the bound

    captured_lens = []
    orig_simulate = bt.simulate

    def spy(score_rows, bars_, params=None, bar_index=None):
        captured_lens.append(len(bars_))
        return orig_simulate(score_rows, bars_, params=params, bar_index=bar_index)

    import unittest.mock as mock
    with mock.patch("optimize.bt.simulate", side_effect=spy):
        opt.sweep_param_walk_forward(
            bars, [], [], [], [], None,
            param_name="exit_composite", candidate_values=candidate_values,
            n_folds=3, purge_bars=20,
        )

    # Calls are grouped fold-by-fold, len(candidate_values) calls per fold,
    # in fold order -- every call within a fold shares that fold's bars.
    assert len(captured_lens) == len(folds) * len(candidate_values)
    for fold_idx, (_, test_range) in enumerate(folds):
        expected_len = test_range[-1] + 1
        chunk = captured_lens[fold_idx * len(candidate_values):(fold_idx + 1) * len(candidate_values)]
        assert chunk == [expected_len] * len(candidate_values)
    # The non-final folds' bound must fall strictly short of the full
    # dataset -- this is what the bug let leak through.
    assert captured_lens[0] < len(bars)


# ---------------------- purged_calendar_walk_forward_splits / RANKING_WEIGHTS --

def _calendar(n=600, start=dt.date(2020, 1, 1)):
    return [(start + dt.timedelta(days=i)).isoformat() for i in range(n)]


def test_purged_calendar_walk_forward_splits_anchored_and_purge_gap():
    calendar = _calendar(600)
    folds = opt.purged_calendar_walk_forward_splits(calendar, n_folds=3, purge_days=60, mode="anchored")
    assert len(folds) == 3
    for fold in folds:
        assert fold["train"][0] == calendar[0]  # anchored: train always starts at calendar[0]
        train_end = dt.date.fromisoformat(fold["train"][1])
        test_start = dt.date.fromisoformat(fold["test"][0])
        assert (test_start - train_end).days >= 60
    # test windows are non-overlapping and cover the tail
    assert folds[0]["test"][1] < folds[1]["test"][0]
    assert folds[-1]["test"][1] == calendar[-1]


def test_purged_calendar_walk_forward_splits_too_little_calendar_returns_empty():
    assert opt.purged_calendar_walk_forward_splits(_calendar(20), n_folds=4, purge_days=60) == []


# --------------------------------------------- train_test_split_by_calendar --

def test_train_test_split_by_calendar_hand_computed():
    # 900 daily dates starting 2020-01-01 -> calendar[-1] == "2022-06-18"
    # (verified independently via plain date arithmetic, not by re-deriving
    # the function under test). 6 months back from 2022-06-18 == 2021-12-18
    # (test_start); walking back from there until a 60-day gap is cleared
    # lands on 2021-10-19 (train_end).
    calendar = _calendar(900)
    assert calendar[-1] == "2022-06-18"
    split = opt.train_test_split_by_calendar(calendar, test_months=6, purge_days=60)
    assert split == {
        "train": (calendar[0], "2021-10-19"),
        "test": ("2021-12-18", "2022-06-18"),
    }


def test_train_test_split_by_calendar_purge_gap_and_ordering():
    calendar = _calendar(900)
    split = opt.train_test_split_by_calendar(calendar, test_months=6, purge_days=60)
    train_start, train_end = split["train"]
    test_start, test_end = split["test"]
    assert train_start == calendar[0]
    assert test_end == calendar[-1]
    assert train_end < test_start
    gap_days = (dt.date.fromisoformat(test_start) - dt.date.fromisoformat(train_end)).days
    assert gap_days >= 60


def test_train_test_split_by_calendar_entire_calendar_within_test_window_returns_none():
    # 150 days (~5 months) of history, asking for a 6-month test window --
    # the test window alone would already swallow the whole calendar,
    # leaving no room for a non-empty train segment.
    calendar = _calendar(150)
    assert opt.train_test_split_by_calendar(calendar, test_months=6, purge_days=60) is None


def test_train_test_split_by_calendar_purge_gap_eats_all_available_train_returns_none():
    # 200 days of history: a 6-month test window leaves only ~17 days of
    # calendar before it, nowhere near the 60-day purge gap required --
    # train would be empty after purging.
    calendar = _calendar(200)
    assert opt.train_test_split_by_calendar(calendar, test_months=6, purge_days=60) is None


def test_train_test_split_by_calendar_empty_calendar_returns_none():
    assert opt.train_test_split_by_calendar([], test_months=6, purge_days=60) is None


# ------------------------------------------------- previous_candidate_eligible --

def test_previous_candidate_eligible_true_when_has_previous_and_source_is_ranking_optimize():
    assert opt.previous_candidate_eligible("ranking_optimize", has_previous=True) is True


def test_previous_candidate_eligible_false_when_source_is_strategy_search():
    assert opt.previous_candidate_eligible("strategy_search", has_previous=True) is False


def test_previous_candidate_eligible_false_when_no_previous_even_if_source_ranking_optimize():
    assert opt.previous_candidate_eligible("ranking_optimize", has_previous=False) is False


def test_previous_candidate_eligible_false_when_no_previous_and_source_strategy_search():
    assert opt.previous_candidate_eligible("strategy_search", has_previous=False) is False


def test_slice_universe_by_date_filters_bars_keeps_factor_series():
    universe = {
        "A": {
            "bars": [{"date": d, "c": 100.0, "v": 1000} for d in _calendar(10)],
            "bar_dates": _calendar(10),
            "revenue_series": [{"usable_date": "2020-01-01", "yoy_pct": 5.0}],
            "roe_series": [{"usable_date": "2020-01-01", "roe_pct": 10.0}],
        }
    }
    sliced = opt._slice_universe_by_date(universe, "2020-01-03", "2020-01-05")
    assert sliced["A"]["bar_dates"] == ["2020-01-03", "2020-01-04", "2020-01-05"]
    assert sliced["A"]["revenue_series"] == universe["A"]["revenue_series"]  # untouched
    assert sliced["A"]["roe_series"] == universe["A"]["roe_series"]


def test_slice_universe_by_date_passes_value_series_through_only_when_present():
    base = {"bars": [{"date": d, "c": 100.0, "v": 1000} for d in _calendar(10)], "bar_dates": _calendar(10),
            "revenue_series": [], "roe_series": []}
    pbr = [{"usable_date": "2020-01-01", "value_score": -2.0}]
    universe = {"WITH": {**base, "value_series": pbr}, "WITHOUT": dict(base)}
    sliced = opt._slice_universe_by_date(universe, "2020-01-03", "2020-01-05")
    assert sliced["WITH"]["value_series"] == pbr
    assert "value_series" not in sliced["WITHOUT"]  # same shape as before for universes lacking it


def test_slice_universe_by_date_drops_codes_with_no_bars_in_range():
    universe = {"A": {"bars": [{"date": "2020-01-01", "c": 100.0, "v": 1000}],
                      "bar_dates": ["2020-01-01"], "revenue_series": [], "roe_series": []}}
    assert opt._slice_universe_by_date(universe, "2021-01-01", "2021-06-01") == {}


def _ranking_universe(n_codes=6, days=500, seed=3):
    """Codes whose momentum/revenue-YoY/ROE all scale with rank (same
    construction as tests/test_factor_eval.py's fixture) -- gives
    sweep_ranking_weights_walk_forward() a real signal to distinguish a
    momentum-heavy candidate from a fundamentals-heavy one."""
    import finlab_factors as ff
    rng = random.Random(seed)
    universe = {}
    for rank in range(n_codes):
        drift = 0.0015 + rank * 0.0012
        d0 = dt.date(2019, 1, 1)
        bars = []
        price = 60.0
        for i in range(days):
            price *= 1 + drift + rng.uniform(-0.01, 0.01)
            bars.append({"date": (d0 + dt.timedelta(days=i)).isoformat(), "c": price, "v": 800_000})
        revenue_rows = []
        rev, growth = 1_000_000.0, 1.001 + rank * 0.0015
        for m in range(30):
            month_date = (dt.date(2017, 1, 1) + dt.timedelta(days=30 * m)).replace(day=1).isoformat()
            revenue_rows.append({"date": month_date, "revenue": rev})
            rev *= growth
        revenue_series = ff.revenue_yoy_series(revenue_rows)
        for r in revenue_series:
            r["usable_date"] = "2019-01-01"
        roe_pct = 4.0 + rank * 2.5
        financials_rows = []
        q0 = dt.date(2017, 1, 1)
        for q in range(6):
            qd = (q0 + dt.timedelta(days=91 * q)).isoformat()
            financials_rows.append({"date": qd, "net_income": roe_pct / 4 * 1_000_000, "equity": 1_000_000})
        roe_series = ff.roe_series(financials_rows)
        for r in roe_series:
            r["usable_date"] = "2019-01-01"
        universe[f"C{rank}"] = {
            "bars": bars, "bar_dates": [b["date"] for b in bars],
            "revenue_series": revenue_series, "roe_series": roe_series,
        }
    return universe


def test_sweep_ranking_weights_walk_forward_shape_and_trial_accounting():
    universe = _ranking_universe()
    candidates = {
        "current": {"revenue": 0.4, "roe": 0.3, "momentum": 0.3},
        "momentum_only": {"revenue": 0.0, "roe": 0.0, "momentum": 1.0},
    }
    result = opt.sweep_ranking_weights_walk_forward(universe, candidates, n_folds=3, purge_days=60)
    assert result is not None
    assert set(result) == {
        "candidates", "plateau", "point_best", "fold_argmax", "candidate_scores",
        "adoption_scores", "dsr", "dsr_of", "pbo", "n_trials", "vs_buy_hold", "decision", "trials",
    }
    usable_folds = len(result["fold_argmax"])
    assert usable_folds > 0
    assert result["n_trials"] == usable_folds * len(candidates)
    assert len(result["trials"]) == result["n_trials"]
    assert all(t["name"] in candidates for t in result["trials"])
    assert all(f in candidates for f in result["fold_argmax"])
    assert set(result["candidate_scores"]) == set(candidates)
    assert set(result["decision"]) == {"accept", "reasons"}


def test_sweep_ranking_weights_walk_forward_insufficient_history_returns_none():
    universe = _ranking_universe(days=60)
    result = opt.sweep_ranking_weights_walk_forward(
        universe, {"a": {"revenue": 1, "roe": 0, "momentum": 0}}, n_folds=4, purge_days=60,
    )
    assert result is None


def test_sweep_ranking_weights_walk_forward_passes_sim_params_through():
    universe = _ranking_universe(n_codes=4, days=500)
    captured = []
    orig_simulate = pb.simulate

    def spy(universe_data, params=None, ranks_cache=None):
        captured.append(dict(params or {}))
        return orig_simulate(universe_data, params=params, ranks_cache=ranks_cache)

    import unittest.mock as mock
    with mock.patch("optimize.pb.simulate", side_effect=spy):
        opt.sweep_ranking_weights_walk_forward(
            universe, {"a": {"revenue": 1, "roe": 0, "momentum": 0}},
            n_folds=2, purge_days=60, sim_params={"top_n": 2},
        )
    assert captured
    assert all(p.get("top_n") == 2 for p in captured)
    assert all(p.get("ranking_weights") == {"revenue": 1, "roe": 0, "momentum": 0} for p in captured)


def test_sweep_ranking_weights_walk_forward_shares_ranks_cache_across_candidates():
    # finlab_factors.factor_ranks() doesn't depend on which named
    # candidate's weights are being scored -- comparing N candidates over
    # the same fold should call it once per (fold, rebalance date), not
    # once per (fold, rebalance date, candidate). Without the per-fold
    # ranks_cache portfolio_backtest.simulate() now threads through, the
    # call count would scale with len(candidates); with it, adding a THIRD
    # candidate identical in cost to the other two must not raise the call
    # count at all (every rebalance date this fold already visited for the
    # first two candidates is already cached).
    import finlab_factors as ff
    import unittest.mock as mock

    universe = _ranking_universe(n_codes=4, days=500)
    two_candidates = {
        "a": {"revenue": 1, "roe": 0, "momentum": 0},
        "b": {"revenue": 0, "roe": 1, "momentum": 0},
    }
    three_candidates = dict(two_candidates, c={"revenue": 0, "roe": 0, "momentum": 1})

    with mock.patch("finlab_factors.factor_ranks", wraps=ff.factor_ranks) as spy:
        opt.sweep_ranking_weights_walk_forward(universe, two_candidates, n_folds=2, purge_days=60)
        two_candidate_calls = spy.call_count

    with mock.patch("finlab_factors.factor_ranks", wraps=ff.factor_ranks) as spy:
        opt.sweep_ranking_weights_walk_forward(universe, three_candidates, n_folds=2, purge_days=60)
        three_candidate_calls = spy.call_count

    assert two_candidate_calls > 0
    assert three_candidate_calls == two_candidate_calls


# --- DSR target: plateau winner, not point_best -------------------------------
# docs/archive/plan_dsr_target_plateau_winner_2026-10.md. The accept gate's DSR must
# describe the candidate the plateau vote picks (the one the scheduled scripts
# adopt), even when a different candidate has the higher MEAN OOS return.

_TAG_WEIGHTS = {
    "A": {"revenue": 0.0, "roe": 0.0, "momentum": 1.0},
    "B": {"revenue": 1.0, "roe": 0.0, "momentum": 0.0},
}


def _sweep_with_scripted_fold_returns(returns_pct_by_name):
    """Run sweep_ranking_weights_walk_forward() with portfolio_backtest.
    simulate() replaced by a fake that returns a scripted OOS return (in %)
    per (candidate, fold): `returns_pct_by_name` = {"A": [r_fold1, ...], ...}."""
    import unittest.mock as mock

    universe = _ranking_universe(n_codes=4, days=900)
    calendar = pb._trading_calendar(universe)
    folds = opt.purged_calendar_walk_forward_splits(calendar, n_folds=4, purge_days=60)
    assert len(folds) == 4
    fold_by_test_end = {f["test"][1]: i for i, f in enumerate(folds)}
    name_by_weights = {tuple(sorted(w.items())): n for n, w in _TAG_WEIGHTS.items()}

    def fake_simulate(universe_data, params=None, ranks_cache=None):
        name = name_by_weights[tuple(sorted(params["ranking_weights"].items()))]
        test_end = max(b["date"] for d in universe_data.values() for b in d["bars"])
        fold_idx = fold_by_test_end[test_end]
        test_start = folds[fold_idx]["test"][0]
        r = returns_pct_by_name[name][fold_idx]
        if r is None:  # no usable OOS curve -> the sweep scores this fold None
            return {"equity_curve": [{"date": test_start, "equity": 100.0}]}
        return {"equity_curve": [{"date": test_start, "equity": 100.0},
                                  {"date": test_end, "equity": 100.0 * (1 + r / 100)}]}

    with mock.patch("optimize.pb.simulate", side_effect=fake_simulate):
        return opt.sweep_ranking_weights_walk_forward(universe, _TAG_WEIGHTS, n_folds=4, purge_days=60)


def _expected_dsr(returns_pct_by_name, chosen, n_trials):
    scores = {n: list(v) for n, v in returns_pct_by_name.items()}
    return opt._pbo_and_dsr(scores, 4, chosen, n_trials)[1]


def test_ranking_sweep_dsr_is_computed_for_plateau_winner_not_point_best():
    # A wins 3 of 4 folds by small margins (plateau winner); B wins one fold
    # by a lot, which lifts its MEAN above A's (point_best).
    scripted = {"A": [3.0, 3.0, 3.0, -10.0], "B": [1.0, 1.0, 1.0, 20.0]}
    result = _sweep_with_scripted_fold_returns(scripted)
    assert result["plateau"]["most_common"] == "A"
    assert result["point_best"]["name"] == "B"
    assert result["dsr_of"] == "A"
    dsr_a = _expected_dsr(scripted, "A", result["n_trials"])
    dsr_b = _expected_dsr(scripted, "B", result["n_trials"])
    assert dsr_a is not None and dsr_b is not None and dsr_a != pytest.approx(dsr_b)
    assert result["dsr"] == pytest.approx(dsr_a)
    # The gate is built from the winner's DSR, not point_best's.
    assert result["decision"] == opt.evaluate_decision(
        result["plateau"], result["pbo"], result["dsr"],
        plateau_width_min_frac=max(opt.PLATEAU_WIDTH_MIN_FRAC, 1 / 2),
    )


def test_ranking_sweep_vs_buy_hold_describes_the_plateau_winner():
    # Same scripted race as above: winner A (3 of 4 folds), point_best B.
    # vs_buy_hold must follow the winner so DSR, plateau and vs_buy_hold all
    # describe one candidate; point_best stays informational.
    scripted = {"A": [3.0, 3.0, 3.0, -10.0], "B": [1.0, 1.0, 1.0, 20.0]}
    result = _sweep_with_scripted_fold_returns(scripted)
    assert result["point_best"]["name"] == "B"
    assert result["vs_buy_hold"]["chosen_name"] == "A" == result["plateau"]["most_common"]
    assert result["vs_buy_hold"]["chosen_oos_mean_return_pct"] == pytest.approx(result["candidate_scores"]["A"])


def test_ranking_sweep_adoption_scores_count_a_none_fold_as_zero_like_the_gates():
    # A has no usable fold-3 curve. candidate_scores skips that fold (mean of
    # the other three = 10); adoption_scores counts it as 0% (7.5), which is
    # what _pbo_and_dsr() feeds the DSR/PBO gates.
    scripted = {"A": [10.0, 10.0, 10.0, None], "B": [8.0, 8.0, 8.0, -20.0]}
    result = _sweep_with_scripted_fold_returns(scripted)
    assert result["candidate_scores"]["A"] == pytest.approx(10.0)
    assert result["adoption_scores"]["A"] == pytest.approx(7.5)
    assert result["adoption_scores"]["B"] == pytest.approx(result["candidate_scores"]["B"])
    assert result["adoption_scores"]["B"] == pytest.approx(1.0)


def test_resolve_with_sweep_adoption_scores_does_not_reward_a_skipped_fold():
    # Using the skipping mean, ic_suggested (10.0) would look better than
    # active (9.0); on the gates' basis (None = 0%) it's 7.5 < 9.0 -> keep.
    scripted = {"A": [10.0, 10.0, 10.0, None], "B": [9.0, 9.0, 9.0, 9.0]}
    result = _sweep_with_scripted_fold_returns(scripted)
    assert result["candidate_scores"]["A"] > result["candidate_scores"]["B"]
    scores = {"ic_suggested": result["adoption_scores"]["A"], "active": result["adoption_scores"]["B"]}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "ic_suggested", False, scores) == "keep"
    # And the skipping mean would have switched:
    skipping = {"ic_suggested": result["candidate_scores"]["A"], "active": result["candidate_scores"]["B"]}
    assert opt.resolve_ranking_weights_action(_ACCEPT, "ic_suggested", False, skipping) == "adopt_suggested"


def test_ranking_sweep_dsr_unchanged_when_winner_is_point_best():
    scripted = {"A": [3.0, 4.0, 2.0, -1.0], "B": [1.0, 1.0, 1.0, -3.0]}
    result = _sweep_with_scripted_fold_returns(scripted)
    assert result["plateau"]["most_common"] == result["point_best"]["name"] == "A"
    assert result["dsr_of"] == "A"
    assert result["dsr"] == pytest.approx(_expected_dsr(scripted, "A", result["n_trials"]))


def test_ranking_sweep_dsr_is_none_when_winner_has_zero_variance():
    # Pins current behavior (docs/archive/plan_dsr_target_plateau_winner_2026-10.md
    # "known boundary"): a flat winner has no Sharpe, so the DSR rule can't
    # fire and evaluate_decision() treats None as "no evidence", not a veto.
    scripted = {"A": [0.0, 0.0, 0.0, 0.0], "B": [-1.0, -2.0, -1.0, -2.0]}
    result = _sweep_with_scripted_fold_returns(scripted)
    assert result["dsr_of"] == "A"
    assert result["dsr"] is None
    assert not any("DSR" in reason for reason in result["decision"]["reasons"])


def test_sweep_ranking_weights_walk_forward_candidate_params_vary_execution_param():
    universe = _ranking_universe()
    weights = {"revenue": 0.4, "roe": 0.3, "momentum": 0.3}
    candidates = {"monthly": dict(weights), "quarterly": dict(weights)}
    result = opt.sweep_ranking_weights_walk_forward(
        universe, candidates, n_folds=3, purge_days=60,
        candidate_params={"quarterly": {"rebalance_every_months": 3}},
    )
    assert result is not None
    scores = result["candidate_scores"]
    assert scores["monthly"] != scores["quarterly"]

    # Same weights and no override -> identical scores, and omitting
    # candidate_params entirely behaves exactly like an empty dict.
    plain = opt.sweep_ranking_weights_walk_forward(universe, candidates, n_folds=3, purge_days=60)
    empty = opt.sweep_ranking_weights_walk_forward(universe, candidates, n_folds=3, purge_days=60, candidate_params={})
    assert plain["candidate_scores"] == empty["candidate_scores"]
    assert plain["candidate_scores"]["monthly"] == plain["candidate_scores"]["quarterly"]
    assert plain["candidate_scores"]["monthly"] == scores["monthly"]
