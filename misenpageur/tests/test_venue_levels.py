# -*- coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pytest
from reportlab.lib.styles import ParagraphStyle

from misenpageur.misenpageur import textflow
from misenpageur.misenpageur.textflow import (
    BulletConfig, DateBoxConfig, clear_style_cache,
    _classify_paragraph, _is_subevent, _mk_style_for_kind, _mk_text_for_kind,
)


@pytest.mark.parametrize("raw,kind,bullet,indent", [
    ("{{SUBEV}}Texte", "SUBEVENT", "▸", 0.0),
    ("{{SUBVENUE}}Texte", "SUBVENUE", "▸", 0.0),
    ("{{SUBEV2}}Texte", "SUBEVENT2", "•", 4.0),
])
def test_niveaux(raw, kind, bullet, indent):
    clear_style_cache()
    cfg = BulletConfig()
    assert _classify_paragraph(raw) == kind
    assert _is_subevent(raw)
    txt, b = _mk_text_for_kind(raw, kind, cfg, 8.0)
    assert b == bullet and "{{" not in txt and txt.endswith("Texte")
    st = _mk_style_for_kind(ParagraphStyle("b", leading=9), kind, cfg, DateBoxConfig(), 8.0, None)
    assert st.bulletIndent == cfg.event_hanging_indent + indent
    assert st.leftIndent == cfg.event_hanging_indent + indent + 4.0


PARAS = ["Mercredi 13", "❑ Festival", "{{SUBVENUE}}Lieu", "{{SUBEV2}}9h : spectacle"]


def _setup():
    import inspect
    from misenpageur.misenpageur.fonts import register_dejavu_sans
    from misenpageur.misenpageur.layout import Section
    from misenpageur.misenpageur.spacing import SpacingConfig, SpacingPolicy
    register_dejavu_sans()
    clear_style_cache()

    def section(h):
        kw = {k: 0.0 for k in inspect.signature(Section).parameters}
        kw.update(w=200.0, h=h)
        return Section(**kw)

    sp = SpacingPolicy(SpacingConfig(0, 0, 0, 0), 10.0)

    def height(paras):
        return textflow.measure_used_height(section(1000.0), [], paras, [], "Helvetica", 8.0, 1.2, 0.0,
                                            "S3", sp, BulletConfig(), DateBoxConfig())

    return section, sp, height


def test_is_header_of():
    h = textflow._is_header_of
    assert h(PARAS[0], PARAS[1]) and h(PARAS[1], PARAS[2]) and h(PARAS[2], PARAS[3])
    assert h("❑ Festival", "{{SUBEV}}x")
    assert not h("{{SUBEV}}x", "{{SUBVENUE}}y")
    assert not h("{{SUBEV2}}x", "{{SUBVENUE}}y")
    assert not h("❑ a", "❑ b")


def test_fit_sans_en_tete_orphelin():
    section, sp, height = _setup()

    def fit(h):
        return textflow.measure_fit_at_fs(None, section(h), PARAS, "Helvetica", 8.0, 1.2, 0.0,
                                          "S3", sp, BulletConfig(), DateBoxConfig())

    assert fit(height(PARAS) + 0.5) == 4
    assert fit(height(PARAS[:3]) + 0.5) == 0


def test_split_deplace_la_chaine_en_b():
    section, sp, height = _setup()
    a_full, _, _, b_full, rest = textflow.plan_pair_with_split(
        None, section(height(PARAS[:3]) + 0.5), section(1000.0), "S3", "S4", PARAS,
        "Helvetica", 8.0, 1.2, 0.0, 0.1, sp, BulletConfig(), DateBoxConfig())
    assert a_full == [] and b_full == PARAS and rest == []


def test_garde_affiche():
    from reportlab.platypus import Paragraph
    _setup()
    p = Paragraph("ligne", ParagraphStyle("b", leading=10, fontSize=8))
    guard = textflow._KeepWithNextGuard([p, p, p])
    assert guard.wrap(200.0, 100.0) == (0, 0)
    assert guard.wrap(200.0, 20.0) == (200.0, 20.0)
