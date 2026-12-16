import pandas as pd

from biduleur.csv_utils import REQUIRED_BASE_COLUMNS
from leTruc.web.inputcheck import check_input_file

VALID_COLUMNS = REQUIRED_BASE_COLUMNS + ["GENRE 1", "NOM SPECTACLE 1"]


def _write_csv(tmp_path, columns, rows=3, name="events.csv"):
    df = pd.DataFrame([{c: "x" for c in columns}] * rows)
    path = tmp_path / name
    df.to_csv(path, index=False, encoding="utf8")
    return str(path)


def test_fichier_valide_compte_les_evenements(tmp_path):
    result = check_input_file(_write_csv(tmp_path, VALID_COLUMNS, rows=3))
    assert result.ok
    assert result.event_count == 3
    assert result.message == "3 événements détectés"


def test_un_seul_evenement_au_singulier(tmp_path):
    result = check_input_file(_write_csv(tmp_path, VALID_COLUMNS, rows=1))
    assert result.message == "1 événement détecté"


def test_colonnes_manquantes(tmp_path):
    result = check_input_file(_write_csv(tmp_path, ["DATE"]))
    assert not result.ok
    assert "Colonnes manquantes" in result.message


def test_fichier_introuvable():
    result = check_input_file("n_existe_pas.csv")
    assert not result.ok
    assert "introuvable" in result.message.lower()


def test_chemin_vide():
    assert not check_input_file("").ok


def test_extension_non_supportee(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("bonjour", encoding="utf8")
    result = check_input_file(str(path))
    assert not result.ok
    assert "non supporté" in result.message
