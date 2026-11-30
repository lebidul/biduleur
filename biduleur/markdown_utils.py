# -*- coding: utf-8 -*-
"""
Mini-markdown (gras / italique) autorisé dans toutes les cellules du tableur.

    **gras**     → <strong>gras</strong>
    *italique*   → <em>italique</em>
    ***les 2***  → <strong><em>les 2</em></strong>

Une `*` isolée (ex. "2 * 3", "* gratuit") reste telle quelle : le marqueur
ouvrant doit être collé au mot suivant, le fermant au mot précédent.

La conversion se fait en deux temps pour survivre aux traitements de casse
(upper(), capfirst, _smart_lower…) : `md_to_marks` remplace les marqueurs par des
caractères privés (zone Unicode d'usage privé), `marks_to_html` les transforme
en balises HTML au moment de produire la sortie.
"""
from __future__ import annotations

import re
from typing import Any

B_OPEN, B_CLOSE, I_OPEN, I_CLOSE = "", "", "", ""
MARKS = (B_OPEN, B_CLOSE, I_OPEN, I_CLOSE)
_MARKS_RE = re.compile("[-]")

_RE_BOLD_ITALIC = re.compile(r"\*\*\*(?=[^\s*])(.+?)(?<=[^\s*])\*\*\*")
_RE_BOLD = re.compile(r"\*\*(?=[^\s*])(.+?)(?<=[^\s*])\*\*")
_RE_ITALIC = re.compile(r"(?<![*\w])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?![*\w])")


def md_to_marks(s: Any) -> Any:
    """Remplace les marqueurs markdown par des caractères privés (no-op si pas de '*')."""
    if not isinstance(s, str) or "*" not in s:
        return s
    s = _RE_BOLD_ITALIC.sub(lambda m: f"{B_OPEN}{I_OPEN}{m.group(1)}{I_CLOSE}{B_CLOSE}", s)
    s = _RE_BOLD.sub(lambda m: f"{B_OPEN}{m.group(1)}{B_CLOSE}", s)
    s = _RE_ITALIC.sub(lambda m: f"{I_OPEN}{m.group(1)}{I_CLOSE}", s)
    return s


def marks_to_html(s: str) -> str:
    """Transforme les caractères privés en balises <strong>/<em>."""
    if not s or not _MARKS_RE.search(s):
        return s
    return (s.replace(B_OPEN, "<strong>").replace(B_CLOSE, "</strong>")
             .replace(I_OPEN, "<em>").replace(I_CLOSE, "</em>"))


def strip_marks(s: str) -> str:
    return _MARKS_RE.sub("", s) if s else s


def md_to_html(s: Any) -> str:
    return marks_to_html(md_to_marks(s))
