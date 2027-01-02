"""[[texte]] : affiché tel que saisi."""
from biduleur.format_utils import format_concert, format_style, format_sv, fmt_prix
from biduleur.markdown_utils import md_to_marks, marks_to_html, strip_marks


def render(formatter, *cells):
    return marks_to_html(formatter(*(md_to_marks(c) for c in cells)))


def concert(artiste, style="", number=1):
    return marks_to_html(format_concert(md_to_marks(artiste), md_to_marks(style), number))


def test_passage_garde_sa_casse_et_le_style_du_champ():
    assert render(format_style, "Dream pop / [[Brighton]], UK") == " <em>(dream pop / Brighton, UK)</em>"


def test_champ_entier_sans_majuscules_ni_gras_automatiques():
    assert concert("[[Penny Arcade]]") == "Penny Arcade"


def test_gras_explicite_a_l_interieur():
    assert concert("[[**Penny** Arcade]]") == "<strong>Penny</strong> Arcade"


def test_gras_explicite_autour():
    assert concert("**[[Penny Arcade]]**") == "<strong><strong>Penny Arcade</strong></strong>"  # comme **x** sans crochets


def test_plus_reste_en_gras():
    assert concert("[[iPhone]]", number=2) == "<strong> + </strong>iPhone"


def test_style_entier():
    assert render(format_style, "[[Brighton]]") == " (Brighton)"


def test_pas_de_capitale_forcee_ni_de_remplacement():
    assert concert("", "[[iDM]]") == "iDM"
    assert render(format_style, "rock [[Théâtre]]") == " <em>(rock Théâtre)</em>"
    assert render(fmt_prix, "[[Gratuit a Vie]]") == "Gratuit a Vie"


def test_spectacle_vivant():
    assert render(lambda p: format_sv(p, "", "", 1), "[[eXistenZ]]") == '"eXistenZ"'


def test_strip_marks_rend_le_texte_saisi():
    assert strip_marks(md_to_marks("[[Brighton]] & **Co**").upper()) == "Brighton & CO"
