# -*- coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from reportlab.lib.styles import ParagraphStyle

from misenpageur.misenpageur import textflow
from misenpageur.misenpageur.textflow import (
    _mk_style_for_kind, BulletConfig, DateBoxConfig, clear_style_cache,
)


def _style_at(leading):
    base = ParagraphStyle("b", fontName="Helvetica", fontSize=8, leading=leading)
    return _mk_style_for_kind(base, "EVENT", BulletConfig(), DateBoxConfig(), 8.0, None)


def test_style_cache_distinguishes_leading():
    clear_style_cache()
    a, b = _style_at(9.0), _style_at(9.4)
    assert a is not b
    assert a.leading == 9.0 and b.leading == 9.4
    assert _style_at(9.0) is a  # même clé -> même objet


def test_measure_used_height_sanity():
    from misenpageur.misenpageur.textflow import measure_used_height, SpacingPolicy
    from misenpageur.misenpageur.spacing import SpacingConfig
    from misenpageur.misenpageur.layout import Section
    import inspect
    from misenpageur.misenpageur.fonts import register_dejavu_sans
    register_dejavu_sans()
    sec_params = inspect.signature(Section).parameters
    kw = {k: 0.0 for k in sec_params}
    kw.update(w=200.0, h=400.0)
    sec = Section(**kw)
    sp = SpacingPolicy(SpacingConfig(0, 0, 0, 0), 10.0)
    args = ("Helvetica", 8.0, 1.2, 2.0, "S3", sp, BulletConfig(), DateBoxConfig())
    assert measure_used_height(sec, [], [], [], *args) == 0.0
    one = measure_used_height(sec, [], ["<p>❑ Un événement</p>"], [], *args)
    two = measure_used_height(sec, [], ["<p>❑ Un événement</p>"] * 2, [], *args)
    assert 0 < one < two
