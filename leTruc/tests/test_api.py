from leTruc.web import settings
from leTruc.web.app import Api


def test_theme_par_defaut_et_persistance(tmp_path, monkeypatch):
    monkeypatch.setenv("LETRUC_SETTINGS_DIR", str(tmp_path))
    assert settings.load_theme() == "dark"
    settings.save_theme("light")
    assert settings.load_theme() == "light"
    settings.save_theme("bizarre")  # valeur invalide ignorée
    assert settings.load_theme() == "light"


def test_get_state(tmp_path, monkeypatch):
    monkeypatch.setenv("LETRUC_SETTINGS_DIR", str(tmp_path))
    st = Api().get_state()
    assert {"version", "schema", "groups", "defaults", "theme", "fonts", "abbreviations"} <= set(st)
    assert st["theme"] == "dark"
    assert st["defaults"]["generate_svg"] is True
    assert isinstance(st["fonts"], list) and st["fonts"]


def test_check_input_fichier_absent(tmp_path):
    r = Api().check_input(str(tmp_path / "nope.xlsx"))
    assert r["ok"] is False and r["message"]


def test_derive_paths(tmp_path):
    r = Api().derive_paths(str(tmp_path / "m.xlsx"))
    assert r["out_pdf"].endswith("m.pdf")
