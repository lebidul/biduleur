# -*- coding: utf-8 -*-
"""
Mini-markdown (gras / italique) autorisé dans toutes les cellules du tableur.

    **gras**     → <strong>gras</strong>
    *italique*   → <em>italique</em>
    ***les 2***  → <strong><em>les 2</em></strong>

Une `*` isolée (ex. "2 * 3", "* gratuit") reste telle quelle : le marqueur
ouvrant doit être collé au mot suivant, le fermant au mot précédent.

    [[texte]]    → affiché tel que saisi (casse conservée)

Un champ (ou un passage mis en forme par l'application) entièrement entre
crochets perd aussi le gras / l'italique automatiques.

La conversion se fait en deux temps pour survivre aux traitements de casse
(upper(), capfirst, _smart_lower…) : `md_to_marks` remplace les marqueurs par des
caractères privés (zone Unicode d'usage privé), `marks_to_html` les transforme
en balises HTML au moment de produire la sortie.
"""
from __future__ import annotations

import re
from typing import Any

B_OPEN, B_CLOSE, I_OPEN, I_CLOSE = "", "", "", ""
V_OPEN, V_CLOSE = "\ue004", "\ue005"  # début / fin d'un passage [[tel quel]]
MARKS = (B_OPEN, B_CLOSE, I_OPEN, I_CLOSE, V_OPEN, V_CLOSE)
# Lettres « tel quel » décalées dans la zone privée U+F0000 : ni upper() ni lower()
# ni les remplacements (théâtre → th.) ne les reconnaissent.
_SHIFT = 0xF0000
_RE_VERBATIM = re.compile(r"\[\[(.+?)\]\]")
_RE_SHIFTED = re.compile("[\U000f0000-\U000ffffd]")
# Balise automatique qui n'entoure que des passages « tel quel » (et ponctuation)
_RE_AUTO_STYLE = re.compile(
    r"<(strong|em)>([\s+(\"]*)((?:\ue004[^\ue005]*\ue005\s*)+)([\s)\"]*)</\1>")
_MARKS_RE = re.compile("[\ue000-\ue005]")

_RE_BOLD_ITALIC = re.compile(r"\*\*\*(?=[^\s*])(.+?)(?<=[^\s*])\*\*\*")
_RE_BOLD = re.compile(r"\*\*(?=[^\s*])(.+?)(?<=[^\s*])\*\*")
_RE_ITALIC = re.compile(r"(?<![*\w])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?![*\w])")


def md_to_marks(s: Any) -> Any:
    """Remplace les marqueurs (**, *, [[ ]]) par des caractères privés."""
    if not isinstance(s, str) or ("*" not in s and "[[" not in s):
        return s
    s = _RE_BOLD_ITALIC.sub(lambda m: f"{B_OPEN}{I_OPEN}{m.group(1)}{I_CLOSE}{B_CLOSE}", s)
    s = _RE_BOLD.sub(lambda m: f"{B_OPEN}{m.group(1)}{B_CLOSE}", s)
    s = _RE_ITALIC.sub(lambda m: f"{I_OPEN}{m.group(1)}{I_CLOSE}", s)
    return _RE_VERBATIM.sub(lambda m: V_OPEN + "".join(map(_shift, m.group(1))) + V_CLOSE, s)


def _shift(c: str) -> str:
    # espaces, marqueurs et caractères sensibles en HTML restent tels quels
    if c.isspace() or c in MARKS or c in '&<>"|' or ord(c) >= 0xFFFE:
        return c
    return chr(_SHIFT + ord(c))


def _unshift(s: str) -> str:
    return _RE_SHIFTED.sub(lambda m: chr(ord(m.group(0)) - _SHIFT), s)


def _drop_auto_style(m: re.Match) -> str:
    tag, lead, verbatim, trail = m.groups()
    if "+" in lead:  # le « + » entre deux spectacles reste en gras
        lead = f"<{tag}>{lead}</{tag}>"
    return f"{lead}{verbatim}{trail}"


def marks_to_html(s: str) -> str:
    """Transforme les caractères privés en balises <strong>/<em> et en texte."""
    if not s or not _MARKS_RE.search(s):
        return s
    n = 1
    while n:
        s, n = _RE_AUTO_STYLE.subn(_drop_auto_style, s)
    s = (s.replace(B_OPEN, "<strong>").replace(B_CLOSE, "</strong>")
          .replace(I_OPEN, "<em>").replace(I_CLOSE, "</em>")
          .replace(V_OPEN, "").replace(V_CLOSE, ""))
    return _unshift(s)


def strip_marks(s: str) -> str:
    return _unshift(_MARKS_RE.sub("", s)) if s else s


def md_to_html(s: Any) -> str:
    return marks_to_html(md_to_marks(s))
