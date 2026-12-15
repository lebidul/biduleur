# -*- coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from misenpageur.misenpageur.fontfit import find_best_font_size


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
