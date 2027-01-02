"""Le nom du lieu n'est pas coupé quand cela n'ajoute aucune ligne."""
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import stringWidth

from misenpageur.misenpageur.textflow import _mk_paragraph

ST = ParagraphStyle("b", fontName="Helvetica", fontSize=10, leading=12)
TXT = 'Artiste inconnu, <span class="lieu">Brasserie Septante-Deux</span>, 21h'


def width(s):
    return stringWidth(s, "Helvetica", 10)


def lines(p, w):
    p.wrap(w, 1e6)
    return [" ".join(words) for _extra, words in p.blPara.lines]


def test_lieu_regroupe_sans_ligne_en_plus():
    w = width("Artiste inconnu, Brasserie Septante") + 1
    out = lines(_mk_paragraph(TXT, ST, None, w), w)
    assert len(out) == 2
    assert out[0] == "Artiste inconnu,"


def test_lieu_coupe_si_le_regrouper_ajoute_une_ligne():
    txt = 'Nom, <span class="lieu">Brasserie Septante-Deux</span> suite-longue'
    w = width("Septante-Deux suite-longue") + 1
    assert width("Brasserie Septante-Deux suite-longue") > w
    out = lines(_mk_paragraph(txt, ST, None, w), w)
    assert len(out) == 2
    assert out[0].endswith("Brasserie")


def test_lieu_plus_large_que_la_colonne():
    w = width("Brasserie Septante")
    out = lines(_mk_paragraph(TXT, ST, None, w), w)
    assert not any("\u00a0" in line for line in out)
