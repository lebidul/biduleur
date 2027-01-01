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
