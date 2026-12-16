import json
from dataclasses import asdict

from leTruc.web import configio, schema


def _payload(**over):
    p = schema.build_defaults({})
    p.update({"input_file": "C:/x/mois.xlsx", "poster_title": "Titre", "page_margin_mm": 2.5,
              "date_separator_type": "box", "date_box_back_color": "#112233", "date_spacing": 6.0,
              "date_font_name": "Georgia", "generate_cover": False, "stories_font_size": 33,
              "cucaracha_type": "text", "cucaracha_value": "Salut\nles amis",
              "print_pdf": True, "split_pdf": True,
              "abbreviations_enabled": {"saint": True, "sainte": False},
              "wordpress": {"publish": True, "page_url": "https://x.fr/wp-admin/post.php?post=1&action=edit"}})
    p.update(over)
    return p


def test_aller_retour(tmp_path):
    dest = tmp_path / "c.json"
    p = _payload()
    configio.export_config(p, str(dest))
    back = configio.import_config(str(dest))
    for k in ("input_file", "poster_title", "page_margin_mm", "date_separator_type", "date_box_back_color",
              "date_spacing", "date_font_name", "generate_cover", "stories_font_size", "cucaracha_type",
              "cucaracha_value", "print_pdf", "split_pdf", "abbreviations_enabled", "wordpress"):
        assert back[k] == p[k], k


def test_separateur_aucun_et_ligne(tmp_path):
    for sep in ("ligne", "aucun"):
        dest = tmp_path / f"{sep}.json"
        configio.export_config(_payload(date_separator_type=sep), str(dest))
        assert configio.import_config(str(dest))["date_separator_type"] == sep


def test_police_identique_au_corps(tmp_path):
    dest = tmp_path / "c.json"
    configio.export_config(_payload(date_font_name="(Identique au corps)"), str(dest))
    assert configio.import_config(str(dest))["date_font_name"] == "(Identique au corps)"


def test_pas_de_secret_wordpress(tmp_path):
    dest = tmp_path / "c.json"
    configio.export_config(_payload(wordpress={"publish": True, "user": "bob", "password": "S3CRET",
                                               "app_password": "S3CRET"}), str(dest))
    text = dest.read_text(encoding="utf-8")
    assert "S3CRET" not in text and "bob" not in text
    assert "publish" in json.loads(text)["_wordpress"]


def test_import_ancien_config_json(tmp_path):
    """Un config.json historique (asdict(Config) + extras) est lu correctement."""
    from leTruc._helpers import _project_defaults
    from misenpageur.misenpageur.config import Config
    cfg = Config.from_yaml(_project_defaults()["config"])
    data = asdict(cfg)
    data["font_name"] = "Georgia"
    data["poster"]["title"] = "Ancien titre"
    data["pdf_layout"]["page_margin_mm"] = 3.0
    data["skip_cover"] = True
    data["_input_file"] = "D:/mois/ancien.xlsx"
    data["_abbreviations_enabled"] = {"saint": True}
    data["_split_pdf"] = True
    data["_wordpress"] = {"publish": False}
    f = tmp_path / "old.json"
    f.write_text(json.dumps(data, default=str), encoding="utf-8")
    got = configio.import_config(str(f))
    assert got["body_font_name"] == "Georgia"
    assert got["poster_title"] == "Ancien titre"
    assert got["page_margin_mm"] == 3.0
    assert got["generate_cover"] is False
    assert got["input_file"] == "D:/mois/ancien.xlsx"
    assert got["abbreviations_enabled"] == {"saint": True}
    assert got["split_pdf"] is True
    assert got["wordpress"] == {"publish": False}


def test_chemin_relatif_resolu_depuis_le_dossier_du_config(tmp_path):
    (tmp_path / "couv.png").write_text("x")
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"cover_image": "couv.png"}), encoding="utf-8")
    assert configio.import_config(str(f))["cover_image"] == str(tmp_path / "couv.png")


def test_cles_absentes_ne_sont_pas_renvoyees(tmp_path):
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"auteur_couv": "Zoé"}), encoding="utf-8")
    assert configio.import_config(str(f)) == {"auteur_couv": "Zoé"}


def test_import_yaml(tmp_path):
    f = tmp_path / "c.yml"
    f.write_text("auteur_couv: Zoé\nposter:\n  title: Hello\n", encoding="utf-8")
    got = configio.import_config(str(f))
    assert got == {"auteur_couv": "Zoé", "poster_title": "Hello"}


def test_import_ancien_config(tmp_path):
    old = {"generate_svg": True, "_print_pdf": False, "_generate_html": True}
    f = tmp_path / "old.json"
    f.write_text(json.dumps(old), encoding="utf-8")
    back = configio.import_config(str(f))
    assert back["svg_pdf"] is True and back["print_pdf"] is False
    assert back["generate_agenda_html"] is True and back["generate_html"] is True


def test_export_cast_numerique(tmp_path):
    dest = tmp_path / "c.json"
    configio.export_config(_payload(page_margin_mm="2,5", stories_font_size="40"), str(dest))
    raw = json.loads(dest.read_text(encoding="utf-8"))
    assert raw["pdf_layout"]["page_margin_mm"] == 2.5 and raw["stories"]["agenda_font_size"] == 40


def test_export_generate_svg_suit_les_cases(tmp_path):
    dest = tmp_path / "c.json"
    configio.export_config(_payload(print_pdf=False, svg_pdf=False), str(dest))
    assert json.loads(dest.read_text(encoding="utf-8"))["generate_svg"] is False
    configio.export_config(_payload(print_pdf=False, svg_pdf=True), str(dest))
    back = configio.import_config(str(dest))
    assert back["svg_pdf"] is True
