# Regroupement festival > lieu > évènements : plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** dans un groupe festival réparti sur plusieurs lieux, ajouter un 2e niveau de regroupement par lieu, rendu dans le PDF, l'affiche, les stories et l'agenda HTML.

**Architecture:** une fonction pure (`biduleur/venue_groups.py`) calcule les blocs par lieu et réordonne les lignes. `event_utils.py` émet deux nouveaux marqueurs (`{{SUBVENUE}}`, `{{SUBEV2}}`) que les moteurs de rendu transforment en retraits et puces.

**Tech Stack:** Python 3.10+, pandas, openpyxl, ReportLab, Pillow, pytest.

**Spec:** `docs/superpowers/specs/2027-01-01-festival-lieu-2-niveaux-design.md`

## Global Constraints

- Aucune nouvelle option : tout dépend de `festival_subgroup_enabled`.
- Activation : au moins 2 lieux distincts dans le groupe, dont au moins un avec 2 évènements ou plus. Sinon la sortie est identique à l'actuelle.
- Identité d'un lieu : (LIEU, VILLE), sans casse ni espaces en trop. Un LIEU vide ne se regroupe pas.
- Puces : `▸` (en-tête de lieu et évènement de festival), `•` (évènement d'un lieu).
- Retraits puce / texte (`h` = `event_hanging_indent`) : niveau 2 `h` / `h + 4`, niveau 3 `h + 4` / `h + 8`.
- Commandes depuis la racine du dépôt, avec `.venv/Scripts/python.exe`.
- `misenpageur/tests/test_theatre_remplacement.py` échoue déjà à l'import (`misenpageur.abbreviations`) : l'ignorer, ne pas le corriger ici.
- Référence avant travaux : 17 tests passent avec ce fichier ignoré.
- Ne jamais ajouter `gcp_creds_biduleur.json` ni d'autres fichiers non suivis : `git add` fichier par fichier.

---

### Task 0 : branche

- [ ] **Step 1 : créer la branche depuis la branche courante**

`fix/pdf-sans-mois-dans-nom` porte les notes de version 2.0.2, absentes de `master`. Partir de `HEAD` évite un conflit. La future PR contiendra ce correctif s'il n'est pas fusionné avant.

```bash
git switch -c feature/festival-lieu-2-niveaux
git add docs/superpowers/specs/2027-01-01-festival-lieu-2-niveaux-design.md docs/superpowers/plans/2027-01-01-festival-lieu-2-niveaux.md
git commit -m "docs: spec et plan du regroupement festival > lieu"
```

---

### Task 1 : calcul des blocs par lieu

**Files:**
- Create: `biduleur/venue_groups.py`
- Test: `biduleur/tests/test_venue_groups.py`

**Interfaces:**
- Consumes: des `dict` de lignes avec les clés `LIEU`, `VILLE`, `HORAIRE`, `PRIX` (constantes de `biduleur.constants`).
- Produces:
  - `hour_minutes(heure) -> int | None`
  - `apply_venue_layout(records: list[dict], group_key: Callable[[dict], Hashable | None], hoisted: dict) -> list[dict]` : `hoisted[clé]` est le dict des champs déjà remontés au festival. Dans les blocs de lieu, annote chaque ligne avec `'_venue_fields': {colonne: valeur}` et la première avec `'_venue_first': '1'`. Les lignes d'un même groupe doivent être contiguës en entrée.

- [ ] **Step 1 : écrire les tests qui échouent**

`biduleur/tests/test_venue_groups.py` :

```python
"""Regroupement par lieu à l'intérieur d'un groupe festival."""
from biduleur.constants import HORAIRE, LIEU, PRIX, VILLE
from biduleur.venue_groups import apply_venue_layout, hour_minutes


def _row(name, lieu, heure, prix="7€", ville="Coulaines"):
    return {"name": name, LIEU: lieu, VILLE: ville, HORAIRE: heure, PRIX: prix}


def _apply(rows, hoisted=None):
    return apply_venue_layout(rows, lambda r: "fest", {"fest": hoisted or {}})


def _names(rows):
    return [r["name"] for r in rows]


def test_hour_minutes():
    assert hour_minutes("9h") == 540
    assert hour_minutes("10h30") == 630
    assert hour_minutes("18h & 21h") == 1080
    assert hour_minutes("20:15") == 1215
    assert hour_minutes("midi") is None
    assert hour_minutes("") is None
    assert hour_minutes(None) is None


def test_un_seul_lieu_ne_change_rien():
    rows = [_row("a", "Salle A", "15h"), _row("b", "salle  a", "9h")]
    out = _apply(rows)
    assert _names(out) == ["a", "b"]
    assert not any("_venue_fields" in r for r in out)


def test_lieux_tous_differents_ne_change_rien():
    out = _apply([_row("a", "Salle A", "15h"), _row("b", "Salle B", "9h")])
    assert _names(out) == ["a", "b"]
    assert not any("_venue_fields" in r for r in out)


def test_blocs_tries_par_heure_numerique():
    rows = [
        _row("salvador20", "Salvador", "20h30"),
        _row("scelia10", "Scélia", "10h30"),
        _row("salvador15", "Salvador", "15h"),
        _row("scelia9", "Scélia", "9h"),
    ]
    out = _apply(rows)
    assert _names(out) == ["scelia9", "scelia10", "salvador15", "salvador20"]
    assert [r.get("_venue_first") for r in out] == ["1", None, "1", None]


def test_champs_communs_au_lieu():
    rows = [_row("a", "A", "9h", "7€"), _row("b", "A", "10h", "7€"), _row("c", "B", "15h", "5€"),
            _row("d", "B", "15h", "8€")]
    out = _apply(rows)
    assert out[0]["_venue_fields"] == {LIEU: "A", VILLE: "Coulaines", PRIX: "7€"}
    assert out[2]["_venue_fields"] == {LIEU: "B", VILLE: "Coulaines", HORAIRE: "15h"}


def test_champs_deja_remontes_au_festival_non_repetes():
    rows = [_row("a", "A", "9h"), _row("b", "A", "10h"), _row("c", "B", "15h"), _row("d", "B", "16h")]
    out = _apply(rows, hoisted={VILLE: "Coulaines", PRIX: "7€"})
    assert out[0]["_venue_fields"] == {LIEU: "A"}


def test_lieu_isole_et_lieu_vide_restent_sans_en_tete():
    rows = [_row("a", "A", "9h"), _row("b", "A", "10h"), _row("seul", "B", "8h"),
            _row("vide", "", "11h"), _row("sans_heure", "", "")]
    out = _apply(rows)
    assert _names(out) == ["seul", "a", "b", "vide", "sans_heure"]
    assert [("_venue_fields" in r) for r in out] == [False, True, True, False, False]


def test_lignes_hors_groupe_intactes():
    rows = [_row("x", "A", "23h"), _row("a", "A", "9h"), _row("b", "A", "10h"), _row("c", "B", "8h"),
            _row("y", "A", "1h")]
    out = apply_venue_layout(rows, lambda r: None if r["name"] in "xy" else "fest", {})
    assert _names(out) == ["x", "c", "a", "b", "y"]
```

- [ ] **Step 2 : vérifier l'échec**

Run: `.venv/Scripts/python.exe -m pytest biduleur/tests/test_venue_groups.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'biduleur.venue_groups'`

- [ ] **Step 3 : implémenter**

`biduleur/venue_groups.py` :

```python
"""Second niveau de regroupement : par lieu, à l'intérieur d'un groupe festival."""
from __future__ import annotations

import re
from itertools import groupby
from typing import Callable, Hashable

from biduleur.constants import HORAIRE, LIEU, PRIX, VILLE
from biduleur.format_utils import _to_str

_HOUR_RE = re.compile(r'(\d{1,2})\s*[h:]\s*(\d{2})?', re.IGNORECASE)


def _clean(value) -> str:
    s = _to_str(value).strip()
    return '' if s.lower() == 'nan' else s


def hour_minutes(heure) -> int | None:
    """Première heure lue dans la cellule, en minutes ; None si illisible."""
    m = _HOUR_RE.search(_clean(heure))
    if not m:
        return None
    return int(m.group(1)) * 60 + int(m.group(2) or 0)


def _venue_key(row: dict) -> tuple[str, str] | None:
    lieu, ville = (" ".join(_clean(row.get(col)).split()).casefold() for col in (LIEU, VILLE))
    return (lieu, ville) if lieu else None


def _sort_value(row: dict) -> float:
    minutes = hour_minutes(row.get(HORAIRE))
    return float('inf') if minutes is None else minutes


def _header_fields(rows: list[dict], hoisted: dict) -> dict:
    """Lieu et ville du bloc, plus heure et prix s'ils sont communs à toutes ses lignes."""
    fields = {}
    for col in (LIEU, VILLE, HORAIRE, PRIX):
        if col in hoisted:
            continue
        values = [_clean(r.get(col)) for r in rows]
        if col in (HORAIRE, PRIX) and len({v.casefold() for v in values}) != 1:
            continue
        if values[0]:
            fields[col] = values[0]
    return fields


def _layout_group(rows: list[dict], hoisted: dict) -> list[dict]:
    venues: dict = {}
    for index, row in enumerate(rows):
        key = _venue_key(row)
        venues.setdefault(key if key else ('', index), []).append(row)
    if sum(1 for k in venues if k[0]) < 2 or all(len(v) < 2 for v in venues.values()):
        return rows

    # sorted() est stable : à heure égale, l'ordre d'origine est conservé
    blocks = sorted((sorted(v, key=_sort_value) for v in venues.values()),
                    key=lambda block: _sort_value(block[0]))
    result = []
    for block in blocks:
        if len(block) >= 2:
            fields = _header_fields(block, hoisted)
            for row in block:
                row['_venue_fields'] = fields
            block[0]['_venue_first'] = '1'
        result.extend(block)
    return result


def apply_venue_layout(records: list[dict],
                       group_key: Callable[[dict], Hashable | None],
                       hoisted: dict) -> list[dict]:
    """Réordonne chaque groupe festival par lieu et annote les lignes des blocs de lieu.

    `group_key(ligne)` vaut None hors groupe. Les lignes d'un groupe sont contiguës.
    `hoisted[clé]` contient les champs déjà remontés dans le sous-en-tête du festival.
    """
    result: list[dict] = []
    for key, rows in groupby(records, key=group_key):
        rows = list(rows)
        result.extend(rows if key is None else _layout_group(rows, hoisted.get(key, {})))
    return result
```

- [ ] **Step 4 : vérifier le succès**

Run: `.venv/Scripts/python.exe -m pytest biduleur/tests/test_venue_groups.py -q`
Expected: `8 passed`

- [ ] **Step 5 : commit**

```bash
git add biduleur/venue_groups.py biduleur/tests/test_venue_groups.py
git commit -m "feat(biduleur): calcul des blocs par lieu dans un groupe festival"
```

---

### Task 2 : émission des marqueurs

**Files:**
- Modify: `biduleur/csv_utils.py` (`parse_bidul`, après le tri `order`, et boucle d'évènements)
- Modify: `biduleur/event_utils.py` (`_parse_bidul_event_impl`)
- Test: `biduleur/tests/test_venue_output.py`

**Interfaces:**
- Consumes: `apply_venue_layout` (Task 1).
- Produces: dans le HTML, `{{SUBVENUE}}<texte>` pour un en-tête de lieu et `{{SUBEV2}}<texte>` pour un évènement d'un lieu, dans des `<p>` sans puce.

- [ ] **Step 1 : écrire les tests qui échouent**

`biduleur/tests/test_venue_output.py` :

```python
"""Sortie HTML du regroupement festival > lieu, depuis un vrai xlsx."""
import html
import re

import openpyxl

from biduleur.constants import (ARTISTE1, DATE, FESTIVAL, GENRE1, HORAIRE, LIEU, PRIX, SPECTACLE1,
                                STYLE1, STYLE_FESTIVAL, VILLE)
from biduleur.csv_utils import parse_bidul

COLUMNS = [DATE, HORAIRE, FESTIVAL, STYLE_FESTIVAL, VILLE, LIEU, PRIX, GENRE1, SPECTACLE1, ARTISTE1, STYLE1]


def _xlsx(tmp_path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(COLUMNS)
    for heure, lieu, ville, prix, nom in rows:
        ws.append(["Mercredi 13", heure, "Région en scène", "", ville, lieu, prix, "sv", nom, "Cie X", ""])
    path = tmp_path / "202701_test_Janvier_2027.xlsx"
    wb.save(path)
    return str(path)


def _paragraphs(text):
    return [html.unescape(p).replace("\u00a0", " ") for p in re.findall(r"<p[^>]*>(.*?)</p>", text, re.S)]


ROWS = [
    ("15h", "Espace Henri Salvador", "Coulaines", "5 à 17€", "Tinkul"),
    ("10h30", "Espace Scélia", "Sargé", "7€", "Cheminements"),
    ("16h15", "Espace Henri Salvador", "Coulaines", "5 à 17€", "Envers"),
    ("9h", "Espace Scélia", "Sargé", "7€", "Loup"),
]


def test_deux_niveaux(tmp_path):
    bidul, agenda, _ = parse_bidul(_xlsx(tmp_path, ROWS), festival_subgroup_enabled=True)
    paras = _paragraphs(bidul)[1:]  # sans la date
    assert paras[0] == "❑ Région en scène"
    assert paras[1] == "{{SUBVENUE}}Espace Scélia, Sargé, 7€"
    assert paras[2].startswith("{{SUBEV2}}9h : ") and "Loup" in paras[2]
    assert paras[3].startswith("{{SUBEV2}}10h30 : ") and "Cheminements" in paras[3]
    assert paras[4] == "{{SUBVENUE}}Espace Henri Salvador, Coulaines, 5 à 17€"
    assert paras[5].startswith("{{SUBEV2}}15h : ")
    assert paras[6].startswith("{{SUBEV2}}16h15 : ")
    assert len(paras) == 7
    for p in (paras[2], paras[3], paras[5], paras[6]):
        assert "Espace" not in p and "€" not in p and not p.rstrip().endswith(",")
    assert "{{SUBVENUE}}" in agenda and "{{SUBEV2}}" in agenda


def test_prix_differents_restent_sur_la_ligne(tmp_path):
    rows = [ROWS[0], ROWS[1], ROWS[2], ("9h", "Espace Scélia", "Sargé", "3€", "Loup")]
    bidul, _, _ = parse_bidul(_xlsx(tmp_path, rows), festival_subgroup_enabled=True)
    paras = _paragraphs(bidul)
    assert "{{SUBVENUE}}Espace Scélia, Sargé" in paras
    assert any(p.startswith("{{SUBEV2}}9h : ") and p.endswith("3€") for p in paras)


def test_un_seul_lieu_rendu_inchange(tmp_path):
    rows = [ROWS[0], ROWS[2]]
    bidul, _, _ = parse_bidul(_xlsx(tmp_path, rows), festival_subgroup_enabled=True)
    assert "{{SUBVENUE}}" not in bidul and "{{SUBEV2}}" not in bidul
    assert bidul.count("{{SUBEV}}") == 2


def test_option_desactivee(tmp_path):
    bidul, _, _ = parse_bidul(_xlsx(tmp_path, ROWS), festival_subgroup_enabled=False)
    assert "{{SUB" not in bidul
```

- [ ] **Step 2 : vérifier l'échec**

Run: `.venv/Scripts/python.exe -m pytest biduleur/tests/test_venue_output.py -q`
Expected: `test_deux_niveaux` et `test_prix_differents_restent_sur_la_ligne` FAIL, les deux autres PASS.

- [ ] **Step 3 : brancher dans `csv_utils.py`**

Ajouter à côté de l'import de `parse_bidul_event` :

```python
from biduleur.venue_groups import apply_venue_layout
```

Dans `parse_bidul`, juste après `sorted_events = [sorted_events[i] for i in order]` (toujours dans le `if festival_subgroup_enabled:`) :

```python
        # 2e niveau : regroupement par lieu à l'intérieur de chaque groupe festival
        def _venue_group_key(r):
            d = r.get(DATE, '') or ''
            f = _fest_key_for_count(r)
            if not f or cnt[(d, f)] < 2 or d in (COLONNE_INFO, COLONNE_FESTIVALS):
                return None
            return d, f

        sorted_events = apply_venue_layout(sorted_events, _venue_group_key, group_common)
```

Dans la boucle, juste après le bloc `common = group_common.get(...)` / `row[col] = ''` (au même niveau que `if use_subgroup_for_event:`, à l'intérieur) :

```python
                    # Champs portés par l'en-tête de lieu : retirés de la ligne
                    for col in row.get('_venue_fields') or {}:
                        row[col] = ''
```

- [ ] **Step 4 : émettre les marqueurs dans `event_utils.py`**

Juste avant le commentaire `# Pour la colonne info, on a besoin du premier NOM SPECTACLE` :

```python
    # 2e niveau : en-tête de lieu avant le premier évènement du bloc
    venue = event.get('_venue_fields') if festival_subgroup_enabled else None
    if venue and event.get('_venue_first'):
        header = (
            f"{format_lieu(venue.get(LIEU, ''))}{format_lieu(venue.get(VILLE, ''))}"
            f"{fmt_heure(venue.get(HORAIRE, ''))}{fmt_prix(venue.get(PRIX, ''))}"
        ).rstrip(", ")
        p_open = P_MD_OPEN.replace("❑ ", "")
        header_para = f"{p_open}{{{{SUBVENUE}}}}{capfirst(header)}{P_MD_CLOSE}"
        line_bidul += header_para
        line_agenda += header_para
```

Puis remplacer le bloc `if festival_subgroup_enabled:` qui écrit `{{SUBEV}}` (en fin de fonction) par :

```python
    if festival_subgroup_enabled:
        # P_MD_OPEN contient "<p style=...>❑ " — on retire le bullet pour SUBEV
        p_open_subev = P_MD_OPEN.replace("❑ ", "")
        marker = "{{SUBEV}}"
        if venue:
            # Évènement d'un lieu : l'heure passe en tête de ligne
            marker = "{{SUBEV2}}"
            hour = heure.rstrip(", ").replace(" ", "\u00A0")
            prix_insecable = prix.replace(" ", "\u00A0")
            body = f"{artistes_styles_str}{prix_insecable}".rstrip(", \u00A0")
            string_event_bidul = string_event_agenda = f"{hour}\u00A0: {body}" if hour else body
        line_bidul += f"{p_open_subev}{marker}{string_event_bidul}{P_MD_CLOSE}"
        line_agenda += f"{p_open_subev}{marker}{string_event_agenda}{P_MD_CLOSE}"
```

- [ ] **Step 5 : vérifier le succès**

Run: `.venv/Scripts/python.exe -m pytest biduleur/tests -q`
Expected: tous PASS. Si une assertion de texte échoue sur la casse ou la ponctuation, afficher `paras` et corriger le code, pas la spec.

- [ ] **Step 6 : commit**

```bash
git add biduleur/csv_utils.py biduleur/event_utils.py biduleur/tests/test_venue_output.py
git commit -m "feat(biduleur): marqueurs SUBVENUE et SUBEV2 pour le niveau lieu"
```

---

### Task 3 : styles et puces (PDF et affiche)

**Files:**
- Modify: `misenpageur/misenpageur/textflow.py` (constantes, `_mk_style_for_kind`, `_mk_text_for_kind`, `_is_subevent`, `_classify_paragraph`)
- Test: `misenpageur/tests/test_venue_levels.py`

**Interfaces:**
- Consumes: les marqueurs de la Task 2.
- Produces: `_classify_paragraph` rend `"SUBVENUE"` ou `"SUBEVENT2"` ; `_is_subevent(raw)` est vrai pour les trois marqueurs (le comptage de l'affiche dans `draw_logic.py` n'a donc pas à changer).

- [ ] **Step 1 : écrire les tests qui échouent**

`misenpageur/tests/test_venue_levels.py` :

```python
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
```

- [ ] **Step 2 : vérifier l'échec**

Run: `.venv/Scripts/python.exe -m pytest misenpageur/tests/test_venue_levels.py -q`
Expected: les cas `SUBVENUE` et `SUBEV2` FAIL (`'DATE' == 'SUBVENUE'`).

- [ ] **Step 3 : implémenter dans `textflow.py`**

Remplacer les constantes `_SUBEV_PREFIX_RE` et `_SUBEVENT_BULLET` (garder `_SUBEV_PREFIX`) par :

```python
# Sous-niveaux d'un groupe festival : marqueur → type de paragraphe
_SUB_MARKERS = {
    _SUBEV_PREFIX: "SUBEVENT",       # évènement du festival
    "{{SUBVENUE}}": "SUBVENUE",      # en-tête de lieu
    "{{SUBEV2}}": "SUBEVENT2",       # évènement d'un lieu
}
_SUB_PREFIX_RE = re.compile(r'^\s*\{\{(?:SUBEV|SUBVENUE|SUBEV2)\}\}')

# ▸ et • sont rendus via DejaVuSans
_SUB_BULLETS = {"SUBEVENT": "▸", "SUBVENUE": "▸", "SUBEVENT2": "•"}
# Retrait de la puce au-delà de event_hanging_indent
_SUB_EXTRA_INDENT = {"SUBEVENT": 0.0, "SUBVENUE": 0.0, "SUBEVENT2": 4.0}
```

Dans `_mk_style_for_kind`, remplacer tout le bloc `if kind == "SUBEVENT":` par :

```python
    if kind in _SUB_BULLETS:
        # La puce de niveau 2 s'aligne avec la 1re lettre du nom du festival au-dessus,
        # celle de niveau 3 avec la 1re lettre du nom du lieu. Texte ~4pt après la puce.
        indent = bullet_cfg.event_hanging_indent + _SUB_EXTRA_INDENT[kind]
        cache_key = (
            kind, base_font, round(base.leading, 4), font_size,
            indent, bullet_cfg.bullet_size_ratio,
        )
        if cache_key in _STYLE_CACHE:
            return _STYLE_CACHE[cache_key]
        style = ParagraphStyle(
            name=f"{base.name}_{kind.lower()}", parent=base,
            leftIndent=indent + 4.0,
            bulletFontSize=font_size * bullet_cfg.bullet_size_ratio,
            bulletFontName=FALLBACK_FONT,
            bulletIndent=indent,
            alignment=TA_JUSTIFY,
        )
        _STYLE_CACHE[cache_key] = style
        return style
```

Dans `_mk_text_for_kind` :

```python
    if kind in _SUB_BULLETS:
        # Retirer le marqueur (la puce est ajoutée séparément)
        raw = _SUB_PREFIX_RE.sub("", raw or "", count=1)
```

à la place du bloc `if kind == "SUBEVENT":` qui utilisait `_SUBEV_PREFIX_RE`, et :

```python
    elif kind in _SUB_BULLETS:
        bullet_text = _SUB_BULLETS[kind]
```

à la place de `elif kind == "SUBEVENT":`.

Remplacer `_is_subevent` par :

```python
def _sub_kind(raw: str) -> Optional[str]:
    """Type d'un paragraphe de sous-niveau festival, ou None."""
    s = (raw or "").lstrip()
    for marker, kind in _SUB_MARKERS.items():
        if s.startswith(marker):
            return kind
    return None


def _is_subevent(raw: str) -> bool:
    """Détecte un paragraphe de sous-niveau festival (évènement ou en-tête de lieu)."""
    return _sub_kind(raw) is not None
```

Dans `_classify_paragraph`, remplacer `if _is_subevent(raw): return "SUBEVENT"` par :

```python
    sub = _sub_kind(raw)
    if sub:
        return sub
```

- [ ] **Step 4 : vérifier le succès**

Run: `.venv/Scripts/python.exe -m pytest misenpageur/tests/test_venue_levels.py misenpageur/tests/test_textflow_cache.py misenpageur/tests/test_fontfit.py -q`
Expected: tous PASS

- [ ] **Step 5 : commit**

```bash
git add misenpageur/misenpageur/textflow.py misenpageur/tests/test_venue_levels.py
git commit -m "feat(misenpageur): styles des niveaux lieu et évènement de lieu"
```

---

### Task 4 : en-têtes jamais orphelins (colonnes et affiche)

**Files:**
- Modify: `misenpageur/misenpageur/textflow.py`
- Test: `misenpageur/tests/test_venue_levels.py`

**Interfaces:**
- Consumes: `_classify_paragraph` (Task 3), `_compute_next_para_need` (existant).
- Produces: `_is_header_of(raw, raw_next) -> bool` ; `_keep_with_next_need(paras, i, w, font_size, base, bullet_cfg, date_box, date_style, spacing_policy, section_name, first_non_event_seen) -> float` ; flowable `_KeepWithNextGuard(paragraphs)`.

- [ ] **Step 1 : ajouter les tests qui échouent**

À la fin de `misenpageur/tests/test_venue_levels.py` :

```python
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
```

- [ ] **Step 2 : vérifier l'échec**

Run: `.venv/Scripts/python.exe -m pytest misenpageur/tests/test_venue_levels.py -q`
Expected: 4 FAIL (`_is_header_of` et `_KeepWithNextGuard` absents, `fit` rend 3 au lieu de 0)

- [ ] **Step 3 : ajouter la logique**

Après `_compute_next_para_need` :

```python
# Profondeur d'un paragraphe : un paragraphe suivi d'un plus profond est un en-tête
_DEPTH = {"DATE": 0, "EVENT": 1, "SUBEVENT": 2, "SUBVENUE": 2, "SUBEVENT2": 3}


def _is_header_of(raw: str, raw_next: str) -> bool:
    """Vrai si `raw` ne doit pas rester seul sans `raw_next`."""
    kind, next_kind = _classify_paragraph(raw), _classify_paragraph(raw_next)
    if kind == "DATE" and next_kind == "IMAGE":
        return True
    if kind not in _DEPTH or next_kind not in _DEPTH:
        return False
    return _DEPTH[next_kind] > _DEPTH[kind]


def _keep_with_next_need(
        paras: List[str], i: int, w: float, font_size: float, base: "ParagraphStyle",
        bullet_cfg: "BulletConfig", date_box: "DateBoxConfig",
        date_style: "DateStyleConfig | None", spacing_policy: "SpacingPolicy",
        section_name: str, first_non_event_seen: bool,
) -> float:
    """Hauteur à réserver sous `paras[i]` pour la chaîne d'en-têtes jusqu'au 1er évènement."""
    need = 0.0
    while i + 1 < len(paras) and _is_header_of(paras[i], paras[i + 1]):
        next_need = _compute_next_para_need(
            paras[i + 1], w, font_size, base, bullet_cfg, date_box, date_style,
            spacing_policy, section_name, first_non_event_seen,
        )
        if next_need <= 0:
            break
        need += next_need
        i += 1
    return need
```

- [ ] **Step 4 : remplacer les 5 tests limités à `DATE`**

Chaque site a la forme `if kind == "DATE" and i < ...:` suivi de `next_raw = ...` et `next_need = _compute_next_para_need(...)`. Les remplacer ainsi.

Dans `measure_fit_at_fs` :

```python
        # CONTRAINTE : aucun en-tête (date, festival, lieu) seul en bas
        next_need = _keep_with_next_need(
            paras_text, i, w, font_size, base, bullet_cfg, date_box, date_style,
            spacing_policy, section_name, first_non_event_seen_in_S5,
        )
        if next_need > 0 and (y - need - next_need) < y0:
            break
```

Dans `draw_section_fixed_fs_with_prelude` : le même bloc, à l'identique.

Dans `draw_section_fixed_fs_with_tail` :

```python
        # CONTRAINTE : aucun en-tête (date, festival, lieu) seul en bas
        next_need = _keep_with_next_need(
            paras_text, i, w, font_size, base, bullet_cfg, date_box, date_style,
            spacing_policy, section_name, first_non_event_seen_in_S5,
        )
        if next_need > 0 and (y - need - next_need) < y0:
            c.restoreState()
            return
```

Dans `plan_pair_with_split`, section A (à l'intérieur de `if needA_full <= remA:`, avant `A_full.append(raw)`) :

```python
            next_need = _keep_with_next_need(
                paras_text, i, wA, font_size, base, bullet_cfg, date_box, date_style,
                spacing_policy, nameA, first_non_event_seen_in_S5_A,
            )
            if next_need > 0 and next_need > remA - needA_full:
                break
```

Section B (à l'intérieur de `if needB <= remB:`, avant `B_full.append(raw)`) :

```python
            next_need = _keep_with_next_need(
                paras_text, i, wB, font_size, base, bullet_cfg, date_box, date_style,
                spacing_policy, nameB, first_non_event_seen_in_S5_B,
            )
            if next_need > 0 and next_need > remB - needB:
                break
```

- [ ] **Step 5 : garde pour l'affiche**

`Frame.addFromList` ignore `keepWithNext` : on insère une garde de hauteur nulle quand la chaîne tient, et qui consomme le reste du cadre sinon.

En tête de `textflow.py`, l'import devient `from reportlab.platypus import Paragraph, Frame, Spacer, Flowable`. Avant `_build_poster_story` :

```python
class _KeepWithNextGuard(Flowable):
    """Envoie au cadre suivant une chaîne d'en-têtes qui ne tient pas dans le cadre courant."""

    def __init__(self, paragraphs: list):
        super().__init__()
        self.paragraphs = paragraphs

    def wrap(self, availWidth, availHeight):
        need = 0.0
        for n, p in enumerate(self.paragraphs):
            _w, h = p.wrap(availWidth, 1e6)
            need += h + (p.getSpaceBefore() if n else 0)
            if n < len(self.paragraphs) - 1:
                need += p.getSpaceAfter()
        self.width, self.height = (0, 0) if need <= availHeight else (availWidth, availHeight)
        return self.width, self.height

    def draw(self):
        pass
```

Dans `_build_poster_story`, remplacer `story: list = []` par `items: list = []`, `story.append(Paragraph(txt, st, bulletText=bullet))` par `items.append((raw, Paragraph(txt, st, bulletText=bullet)))`, et le `return story` par :

```python
    story: list = []
    chained = False  # le paragraphe courant est déjà couvert par une garde
    for i, (raw, para) in enumerate(items):
        j = i
        while j + 1 < len(items) and _is_header_of(items[j][0], items[j + 1][0]):
            j += 1
        if j > i and not chained:
            story.append(_KeepWithNextGuard([p for _r, p in items[i:j + 1]]))
        chained = j > i
        story.append(para)
    return story
```

- [ ] **Step 6 : vérifier le succès**

Run: `.venv/Scripts/python.exe -m pytest misenpageur/tests biduleur/tests -q --ignore=misenpageur/tests/test_theatre_remplacement.py`
Expected: tous PASS

- [ ] **Step 7 : commit**

```bash
git add misenpageur/misenpageur/textflow.py misenpageur/tests/test_venue_levels.py
git commit -m "feat(misenpageur): aucun en-tête de date, festival ou lieu orphelin"
```

---

### Task 5 : stories et agenda HTML

**Files:**
- Modify: `misenpageur/misenpageur/image_builder.py`
- Modify: `biduleur/format_utils.py` (`_prettify_agenda_html`)
- Test: `misenpageur/tests/test_venue_exports.py`

**Interfaces:**
- Consumes: les marqueurs de la Task 2.
- Produces: `_group_agenda_days(paragraphs) -> list[tuple[str, list[tuple[int, str]]]]` (niveau 1 à 3, texte) ; `_chain_height(items, i) -> float`, où un item est `("event", lignes, hauteur, niveau)`.

- [ ] **Step 1 : écrire les tests qui échouent**

`misenpageur/tests/test_venue_exports.py` :

```python
# -*- coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from biduleur.format_utils import _prettify_agenda_html
from misenpageur.misenpageur.config import StoryConfig
from misenpageur.misenpageur.image_builder import _chain_height, _create_story_agenda, _group_agenda_days

PARAS = ["Mercredi 13", "❑ Festival", "{{SUBVENUE}}Lieu", "{{SUBEV2}}9h : spectacle", "{{SUBEV}}isolé"]


def test_niveaux_des_stories():
    assert _group_agenda_days(PARAS) == [
        ("MERCREDI 13", [(1, "Festival"), (2, "Lieu"), (3, "9h : spectacle"), (2, "isolé")])
    ]


def test_chaine_d_en_tetes():
    items = [("event", [], 10, 1), ("event", [], 20, 2), ("event", [], 30, 3), ("event", [], 40, 2)]
    assert _chain_height(items, 0) == 60
    assert _chain_height(items, 1) == 50
    assert _chain_height(items, 2) == 30


def test_generation_des_stories(tmp_path):
    cfg = StoryConfig(output_dir=str(tmp_path))
    assert _create_story_agenda(cfg, PARAS) == 1
    assert (tmp_path / "story_agenda_01.png").is_file()


def test_agenda_html_sans_marqueur():
    body = "".join(f"<p>{p}</p>" for p in PARAS)
    out = _prettify_agenda_html(body)
    assert "{{" not in out and "▸" in out and "•" in out
```

- [ ] **Step 2 : vérifier l'échec**

Run: `.venv/Scripts/python.exe -m pytest misenpageur/tests/test_venue_exports.py -q`
Expected: FAIL, `ImportError: cannot import name '_chain_height'`

- [ ] **Step 3 : stories**

Dans `image_builder.py`, remplacer `_STORY_EVENT_MARKERS` et son commentaire par :

```python
# Marqueurs des sous-niveaux d'un festival → niveau d'affichage
_STORY_MARKER_LEVELS = {"{{SUBEV2}}": 3, "{{SUBVENUE}}": 2, "{{SUBEV}}": 2, "{{SUBFEST}}": 1}
_STORY_BULLETS = {1: "□", 2: "▸", 3: "•"}
```

Dans `_group_agenda_days`, changer le type de retour en `List[tuple[str, List[tuple[int, str]]]]`, la docstring en « (titre du jour, [(niveau, texte)]) », et remplacer la branche `elif` des évènements par :

```python
        elif _is_event(para_html) or text.startswith(tuple(_STORY_MARKER_LEVELS)):
            if not days:
                days.append(("", []))
            level = 1
            for marker, marker_level in _STORY_MARKER_LEVELS.items():
                if text.startswith(marker):
                    level, text = marker_level, text.removeprefix(marker).strip()
                    break
            days[-1][1].append((level, _strip_leading_bullet(text)))
```

Avant `_create_story_agenda` :

```python
def _chain_height(items: list, i: int) -> float:
    """Hauteur de l'item `i` et de la chaîne d'en-têtes qui le suit jusqu'au 1er évènement."""
    height = items[i][2]
    while i + 1 < len(items) and items[i + 1][3] > items[i][3]:
        i += 1
        height += items[i][2]
    return height
```

Dans `_create_story_agenda`, après `font_event = ...` :

```python
    font_bullet = _get_font("DejaVu Sans", cfg.agenda_font_size)  # ▸ et • absents de certaines polices
```

Remplacer `_event_item` :

```python
    def _event_item(level: int, text: str):
        lines = _wrap_measured(text, font_event, event_width - (level - 1) * indent)
        return ("event", lines, len(lines) * event_line_h + event_gap, level)
```

Remplacer `event_items = [_event_item(e) for e in events]` par `event_items = [_event_item(*e) for e in events]`, le calcul de `first_chunk` par :

```python
            first_chunk = date_item[2] + (_chain_height(event_items, 0) if event_items else 0)
```

la boucle `for item in event_items:` par :

```python
        for idx, item in enumerate(event_items):
            # Un en-tête ne reste pas seul en bas d'image
            if used + _chain_height(event_items, idx) > avail and pages[-1]:
                _new_page()
```

(le reste du corps de boucle, rappel « (SUITE) » compris, ne change pas), et le dessin des évènements par :

```python
            else:
                level = item[3]
                x = margin + (level - 1) * indent
                for n, line in enumerate(item[1]):
                    if n == 0:
                        draw.text((x, y), _STORY_BULLETS[level],
                                  font=font_event if level == 1 else font_bullet, fill=text_color)
                    draw.text((x + indent, y), line, font=font_event, fill=text_color)
                    y += event_line_h
                y += event_gap
```

- [ ] **Step 4 : agenda HTML**

Dans `_prettify_agenda_html`, remplacer l'étape `# 3)` par :

```python
    # 3) Sous-niveaux festival : indentation + puce
    for marker, width, bullet in (('{{SUBEV}}', '2.2em', '▸'), ('{{SUBVENUE}}', '2.2em', '▸'),
                                  ('{{SUBEV2}}', '4em', '•')):
        body = body.replace(
            marker,
            f'<span style="display:inline-block;width:{width}">&nbsp;</span>'
            f'<span style="color:#b8860b;font-weight:bold">{bullet}</span>&nbsp;'
        )
```

et citer les deux nouveaux marqueurs dans la docstring.

- [ ] **Step 5 : vérifier le succès**

Run: `.venv/Scripts/python.exe -m pytest misenpageur/tests biduleur/tests -q --ignore=misenpageur/tests/test_theatre_remplacement.py`
Expected: tous PASS

- [ ] **Step 6 : commit**

```bash
git add misenpageur/misenpageur/image_builder.py biduleur/format_utils.py misenpageur/tests/test_venue_exports.py
git commit -m "feat: niveau lieu dans les stories et l'agenda HTML"
```

---

### Task 6 : vérification sur le Bidul de janvier 2027 et notes de version

**Files:**
- Modify: `RELEASE_NOTES.md`, `leTruc/web/schema.py:163`

- [ ] **Step 1 : générer dans un dossier de travail, sans écraser les fichiers existants**

```bash
mkdir -p .superpowers/verif
cp "C:/Users/thiba/tibo/bidul/miseEnPage/2701/202701_tapage_biduleur_Janvier_2027.v2.xlsx" .superpowers/verif/
cp "C:/Users/thiba/tibo/bidul/miseEnPage/2701/debug_run_2027-01-01_03-28-19/config.json" .superpowers/verif/
```

Lancer Le Truc (`.venv/Scripts/python.exe run_gui.py`), importer `.superpowers/verif/config.json`, remplacer le fichier d'entrée par la copie du xlsx, cocher « Regrouper par festival », les stories et « Agenda HTML », puis créer. Vérifier que tous les chemins de sortie pointent dans `.superpowers/verif` avant de lancer.

- [ ] **Step 2 : contrôler**

- PDF, mercredi 13 : Scélia (9h, 10h30, 11h50, 13h30) puis Henri Salvador (15h, 16h15, 18h15, 20h30), 3 niveaux lisibles.
- Aucun en-tête de festival ou de lieu en bas de colonne (pages 1-2 et affiche).
- Stories et agenda HTML : pas de `{{…}}`, retraits corrects.
- Taille de police : à comparer à 7,50 pt (pages) et 5,57 pt (affiche).

- [ ] **Step 3 : documenter**

En tête de `RELEASE_NOTES.md` :

```markdown
# Bidul v2.1.0 - Regroupement par lieu dans les festivals

## ✨ Nouveautés
*   « Regrouper par festival » ajoute un 2e niveau quand un festival occupe plusieurs lieux le même jour : en-tête de lieu (lieu, ville, tarif commun), puis les évènements, heure en tête, triés par heure.
*   Rendu dans le PDF, l'affiche, les stories et l'agenda HTML.
*   Un en-tête de date, de festival ou de lieu ne reste plus seul en bas de colonne.

---

```

Dans `leTruc/web/schema.py`, l'aide de `festival_subgroup_enabled` devient :

```python
    "festival_subgroup_enabled": "Regroupe les événements d'un même festival sous un sous-titre, puis par lieu.",
```

- [ ] **Step 4 : commit**

```bash
git add RELEASE_NOTES.md leTruc/web/schema.py
git commit -m "docs: notes de version 2.1.0 (regroupement par lieu)"
```
