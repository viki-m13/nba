"""Unit tests for wp / tm / player models.  Run:  python3 -m pytest -q src/espn/tests  (or python3 src/espn/tests/test_models.py)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import wp, tm, player


def test_wp_shape_range_determinism():
    m = np.array([-20, -5, 0, 5, 20]); t = np.array([100, 600, 1500, 60, 5]); per = np.array([4, 4, 3, 4, 4])
    a = wp.win_prob(m, t, per, 0.5); b = wp.win_prob(m, t, per, 0.5)
    assert a.shape == (5,) and np.all((a >= 0) & (a <= 1)) and np.array_equal(a, b)
    assert np.isscalar(float(wp.win_prob(0, 2880, 1, 0.5)))


def test_wp_monotone_margin_and_p0():
    ms = np.arange(-30, 31)
    for t in (2880, 1440, 300, 60, 10):
        p = wp.win_prob(ms, t, 4 if t < 2880 else 1, 0.5)
        assert np.all(np.diff(p) >= -1e-9), t
    p0s = np.linspace(0.05, 0.95, 19)
    p = wp.win_prob(0, 1500, 3, p0s)
    assert np.all(np.diff(p) > 0)


def test_wp_boundaries_and_symmetry():
    assert abs(wp.win_prob(0, 2880, 1, 0.5) - 0.5) < 0.02
    assert abs(wp.win_prob(0, 2880, 1, 0.7) - 0.7) < 0.04
    assert wp.win_prob(1, 0, 4, 0.5) > 0.97 and wp.win_prob(-1, 0, 4, 0.5) < 0.03
    assert wp.win_prob(15, 120, 4, 0.5) > 0.995
    s = wp.win_prob(7, 400, 4, 0.6) + wp.win_prob(-7, 400, 4, 0.4)
    assert abs(s - 1) < 0.05
    # possession matters in the last seconds when close
    assert wp.win_prob(2, 15, 4, 0.5, poss=1) > wp.win_prob(2, 15, 4, 0.5, poss=-1)


def test_tm_total_line_monotone_and_limits():
    lines = np.arange(190.5, 250.5, 4.0)
    p = tm.p_total_over(100, 1440, 0, lines, period=3)
    assert np.all(np.diff(p) < 0) and p[0] > 0.9 and p[-1] < 0.1
    assert tm.p_total_over(210, 0, 5, 209.5, period=4) > 0.95      # game over at 210
    assert tm.p_total_over(210, 0, 5, 214.5, period=4) < 0.05
    assert tm.p_total_over(100, 1440, 0, 200.5, period=3) == tm.p_total_over(100, 1440, 0, 200.5, period=3)


def test_tm_quantile_consistency():
    for q in (0.2, 0.5, 0.8):
        x = tm.total_quantile(110, 1500, 3, q, period=3)
        p = tm.p_total_over(110, 1500, 3, x, period=3)
        assert abs(p - (1 - q)) < 0.04, (q, p)


def test_tm_blowout_slower_and_close_game_fouls():
    # same points so far & time: blowout should have lower expected remaining points than a tied game in the last 4 minutes
    q_blow = tm.total_quantile(190, 240, 28, 0.5, period=4)
    q_close = tm.total_quantile(190, 240, 1, 0.5, period=4)
    assert q_close > q_blow


def test_margin_over_monotone_and_ot():
    s = np.arange(-15.5, 16, 5.0)
    p = tm.p_margin_over(100, 1440, 0, s, period=3)
    assert np.all(np.diff(p) < 0)
    assert abs(tm.p_margin_over(100, 1440, 0, 0.5, period=3, p0=0.5) - 0.5) < 0.05
    po = tm.p_ot([0, 6], [10, 10], cur_total=200, period=4)
    assert po[0] > po[1] and 0 <= po[1] <= 1


def test_player_monotone_and_trivial():
    ks = np.arange(0, 40)
    p = player.p_player_ge("pts", 12, ks, 20.0, 1440, 0, rate_pm=0.6, exp_min=32, starter=1)
    assert np.all(np.diff(p) <= 1e-12) and p[12] == 1.0 and p[0] == 1.0 and p[-1] < 0.05
    lo = player.p_player_over("pts", 10, 20.5, 18.0, 1200, 0, rate_pm=0.5, exp_min=30, starter=1)
    hi = player.p_player_over("pts", 16, 20.5, 18.0, 1200, 0, rate_pm=0.5, exp_min=30, starter=1)
    assert hi > lo
    # blowout with few minutes left: very unlikely to need many more points
    assert player.p_player_over("pts", 18, 24.5, 30.0, 200, 30, rate_pm=0.6, exp_min=34, starter=1, on_court=0) < 0.05
    for st in ("reb", "ast"):
        assert 0 <= float(player.p_player_ge(st, 3, 8, 20.0, 1440, 0, starter=1)) <= 1


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
