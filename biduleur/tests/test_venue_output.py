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
    text = re.sub(r'<span class="lieu">(.*?)</span>', r"\1", text)  # balise de mise en page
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
