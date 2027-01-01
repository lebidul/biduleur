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
