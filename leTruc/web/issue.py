# leTruc/web/issue.py
"""Année / mois / numéro du Bidul : déduits du nom du fichier d'entrée (logique pure, sans interface)."""
from __future__ import annotations

# Point de repère : d'après indexer/corpus/biduls.description.csv, le Bidul 309 est le fichier
# 202601_tapage_biduleur_Janvier_2026 (306 = octobre 2025 ; juillet-août 2024 = 293 ; juillet-août 2025 = 304, confirmé par
# l'équipe : la mention « Juillet-août » en face de 303 dans ce CSV est décalée d'un numéro).
# Le Bidul d'été (juillet + août) ne porte QU'UN numéro : août partage celui de juillet.
# Cette règle donne décembre 2026 = 319 (cohérent avec les tests de publisher).
# Attention : indexer/cli.get_bidul_numero (280 = mai 2023, 12 numéros par an) ignore le Bidul d'été
# et dérive donc d'un numéro après chaque été ; elle n'est pas reprise ici.
REF_YEAR, REF_MONTH, REF_NUMBER = 2026, 1, 309

# Sans accents : la police du poster n'en a pas (et les slugs WordPress non plus).
MOIS = ("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
        "aout", "septembre", "octobre", "novembre", "decembre")


def _rank(year: int, month: int) -> int:
    """Rang du mois dans la suite des numéros (août compte avec juillet)."""
    augusts = (year - 1) + (1 if month >= 8 else 0)  # nombre d'août écoulés (inclus) depuis l'an 0
    return year * 12 + (month - 1) - augusts


def issue_number(year: int, month: int) -> int:
    """Numéro du Bidul du mois (year, month). Juillet et août : même numéro."""
    return REF_NUMBER + _rank(year, month) - _rank(REF_YEAR, REF_MONTH)


def parse_filename(path: str) -> tuple[int, int] | None:
    """(année, mois) lus dans le nom du fichier (AAAAMM_… ou nom de mois + année), None sinon."""
    try:
        from biduleur.agenda_table import _year_month
        return _year_month(str(path or "").strip())
    except Exception:
        return None


def derive_issue(path: str, summer_mode: bool = False) -> dict:
    """{year, month, number} déduits du fichier ; valeurs vides si le nom n'est pas reconnu.

    En mode été, le mois est le premier des deux (celui du fichier) ; le numéro est le même
    que celui de juillet/août, quel que soit le mois lu.
    """
    ym = parse_filename(path)
    if not ym:
        return {"year": "", "month": "", "number": ""}
    year, month = ym
    return {"year": year, "month": month, "number": issue_number(year, month)}


def parse_values(year, month, number) -> tuple[tuple[int, int, int] | None, dict[str, str]]:
    """Valide les trois champs saisis. Renvoie ((année, mois, numéro) | None, erreurs par champ)."""
    errors: dict[str, str] = {}
    out = []
    for key, raw, label in (("issue_year", year, "année"), ("issue_month", month, "mois"),
                            ("issue_number", number, "numéro")):
        s = str(raw if raw is not None else "").strip()
        if not s:
            out.append(None)
            continue  # champ vide : accepté tant que rien n'en a besoin
        if not s.isdigit():
            errors[key] = f"L'{label} doit être un nombre entier." if label != "mois" else "Le mois doit être un nombre entier (1 à 12)."
            out.append(None)
            continue
        v = int(s)
        if key == "issue_year" and not (1997 <= v <= 2100 and len(s) == 4):
            errors[key] = "L'année doit avoir 4 chiffres (ex. 2026)."
        elif key == "issue_month" and not (1 <= v <= 12):
            errors[key] = "Le mois doit être compris entre 1 et 12."
        elif key == "issue_number" and v <= 0:
            errors[key] = "Le numéro doit être un entier positif (ex. 319)."
        out.append(v)
    if errors:
        return None, errors
    return (out[0], out[1], out[2]), errors


def default_title(year, month, summer_mode: bool = False) -> str:
    """Titre par défaut du poster, ex. « Le Bidul decembre 2026 » ; en été « Le Bidul juillet-aout 2026 »."""
    try:
        y, m = int(year), int(month)
    except (TypeError, ValueError):
        return ""
    if not (1 <= m <= 12 and y > 0):
        return ""
    if not summer_mode:
        return f"Le Bidul {MOIS[m - 1]} {y}"
    m2, y2 = (m % 12) + 1, y + (1 if m == 12 else 0)
    if y2 != y:
        return f"Le Bidul {MOIS[m - 1]} {y} - {MOIS[m2 - 1]} {y2}"
    return f"Le Bidul {MOIS[m - 1]}-{MOIS[m2 - 1]} {y}"
