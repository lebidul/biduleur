import inspect

from leTruc._helpers import run_pipeline
from leTruc.web import schema


def _params():
    return inspect.signature(run_pipeline).parameters


def test_chaque_cle_est_un_parametre_de_run_pipeline():
    inconnus = [f.key for f in schema.FIELDS if f.key not in _params()]
    assert inconnus == []


def test_tous_les_parametres_obligatoires_sont_couverts():
    requis = {n for n, p in _params().items()
              if p.default is inspect.Parameter.empty and n != "status_queue"}
    # les chemins de sortie sont dérivés, mais restent des champs du schéma
    manquants = requis - {f.key for f in schema.FIELDS}
    assert manquants == set()


def test_cles_uniques_et_types_connus():
    cles = [f.key for f in schema.FIELDS]
    assert len(cles) == len(set(cles))
    types = {"bool", "str", "text", "int", "float", "choice", "color", "font", "file", "savefile", "dir"}
    assert {f.type for f in schema.FIELDS} <= types
    for f in schema.FIELDS:
        if f.type == "choice":
            assert f.choices, f.key


def test_visible_if_pointe_vers_un_champ_existant():
    for f in schema.FIELDS:
        if f.visible_if:
            assert f.visible_if["key"] in schema.FIELDS_BY_KEY, f.key


def test_defauts_issus_de_config_yml():
    d = schema.build_defaults({"body_font_name": "Zorglub", "skip_cover": True, "stories_enabled": False})
    assert d["body_font_name"] == "Zorglub"
    assert d["generate_cover"] is False
    assert d["generate_stories"] is False


def test_defauts_valeurs_attendues():
    d = schema.build_defaults({})
    assert d["generate_svg"] is True
    assert d["print_pdf"] is False
    assert d["generate_stories"] is True
    assert d["generate_html"] is False
    assert set(d) == {f.key for f in schema.FIELDS}


def test_schema_for_js_serialisable():
    import json
    json.dumps(schema.schema_for_js())
