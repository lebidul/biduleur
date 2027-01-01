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
