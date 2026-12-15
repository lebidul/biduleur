# -*- coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from misenpageur.misenpageur.fontfit import find_best_font_size, find_best_leading_stretch


def test_monotone_converges_to_threshold():
    best = find_best_font_size(lambda fs: fs <= 7.3, 5, 30, epsilon=0.005, scan_range=0)
    assert 7.3 - 0.01 <= best <= 7.3


def test_result_always_fits():
    pred = lambda fs: fs <= 8.123  # noqa: E731
    best = find_best_font_size(pred, 5, 30)
    assert pred(best)


def test_finer_than_legacy():
    pred = lambda fs: fs <= 7.55  # noqa: E731
    legacy = find_best_font_size(pred, 5, 30, epsilon=0.1, scan_range=0, max_iter=10)
    fine = find_best_font_size(pred, 5, 30)
    assert fine >= legacy and fine > 7.54


def test_scan_recovers_from_non_monotone_gap():
    # Faux plafond : ne tient pas entre 7.0 et 7.2, mais tient de nouveau jusqu'à 7.3.
    pred = lambda fs: fs <= 7.0 or 7.2 <= fs <= 7.3  # noqa: E731
    no_scan = find_best_font_size(pred, 5, 7.6, epsilon=0.005, scan_range=0)
    scan = find_best_font_size(pred, 5, 7.6, epsilon=0.005, scan_range=0.4, scan_step=0.02)
    assert scan >= no_scan
    assert pred(scan)


def test_nothing_fits_returns_lo():
    assert find_best_font_size(lambda fs: False, 5, 30) == 5


def test_deterministic():
    pred = lambda fs: fs <= 6.789  # noqa: E731
    assert find_best_font_size(pred, 5, 30) == find_best_font_size(pred, 5, 30)


def test_stretch_respects_max_and_picks_largest_fitting():
    assert find_best_leading_stretch(lambda k: True, 0.05) == 1.05
    r = find_best_leading_stretch(lambda k: k <= 1.0333, 0.05)
    assert 1.03 <= r <= 1.0333
    assert find_best_leading_stretch(lambda k: k <= 1.0333, 0.02) == 1.02


def test_stretch_disabled_or_nothing_fits_is_one():
    assert find_best_leading_stretch(lambda k: True, 0.0) == 1.0
    assert find_best_leading_stretch(lambda k: False, 0.05) == 1.0


def test_stretch_non_monotone_and_deterministic():
    f = lambda k: not (1.02 < k < 1.04)
    assert find_best_leading_stretch(f, 0.05) == 1.05
    g = lambda k: k <= 1.02 or k == 1.045
    assert find_best_leading_stretch(g, 0.05) == 1.045
    assert find_best_leading_stretch(g, 0.05) == find_best_leading_stretch(g, 0.05)


def test_returned_value_is_exactly_a_true_call():
    calls = []

    def pred(fs):
        calls.append((fs, fs <= 7.31234))
        return fs <= 7.31234

    best = find_best_font_size(pred, 5, 30)
    assert best in {v for v, ok in calls if ok}
    assert best == round(best, 4)


def test_nonsmooth_boundary_returned_value_was_tested():
    # Ne tient que pour des valeurs arrondies à 4 décimales <= seuil (valeur exacte non lissée).
    calls = []

    def pred(fs):
        calls.append(fs)
        return fs == round(fs, 4) and fs <= 7.1234

    best = find_best_font_size(pred, 5, 30, epsilon=0.0001, scan_range=0.1, scan_step=0.013)
    assert best in calls and pred(best)


def test_resolve_leading_stretch_forced_never_stretches():
    from types import SimpleNamespace
    from misenpageur.misenpageur.fontfit import resolve_leading_stretch
    cfg = SimpleNamespace(leading_stretch_enabled=True, leading_stretch_max=0.05)
    called = []
    sim = lambda k: called.append(k) or True  # noqa: E731
    assert resolve_leading_stretch(cfg, True, sim) == 1.0 and not called
    assert resolve_leading_stretch(cfg, False, sim) == 1.05
    cfg.leading_stretch_enabled = False
    assert resolve_leading_stretch(cfg, False, sim) == 1.0
    cfg.leading_stretch_enabled, cfg.leading_stretch_max = True, 0.0
    assert resolve_leading_stretch(cfg, False, sim) == 1.0
