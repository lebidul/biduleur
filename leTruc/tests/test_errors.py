from leTruc.web.errors import explain_error


def test_message_deja_lisible_reste_tel_quel():
    msg = "Colonnes manquantes dans le fichier :\n\n• DATE"
    result = explain_error(msg)
    assert result.headline == msg
    assert result.detail == ""


def test_message_vide():
    result = explain_error("")
    assert "inconnue" in result.headline
    assert result.detail == ""


def test_message_none():
    assert explain_error(None).detail == ""


def test_traceback_generique_replie_le_detail():
    msg = (
        "ZeroDivisionError: division by zero\n\n"
        "Traceback (most recent call last):\n  File \"x.py\", line 1\n"
        "ZeroDivisionError: division by zero"
    )
    result = explain_error(msg)
    assert result.headline.startswith("Une erreur inattendue est survenue")
    assert "ZeroDivisionError: division by zero" in result.headline
    assert "Traceback" not in result.headline
    assert result.detail == msg


def test_keyerror_devient_colonne_introuvable():
    msg = "KeyError: 'LIEU'\n\nTraceback (most recent call last):\n  ...\nKeyError: 'LIEU'"
    result = explain_error(msg)
    assert "colonne" in result.headline.lower()
    assert "LIEU" in result.headline
    assert result.detail == msg
