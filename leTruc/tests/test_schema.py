import inspect

from leTruc._helpers import run_pipeline
from leTruc.web import schema


def _params():
    return inspect.signature(run_pipeline).parameters


# Cases de la page converties par service.build_pipeline_kwargs (svg_pdf -> svg_for_pdf, generate_svg).
_DERIVED = {"svg_pdf", "generate_svg"}


def test_chaque_cle_est_un_parametre_de_run_pipeline():
    inconnus = [f.key for f in schema.FIELDS if f.key not in _params() and f.key not in _DERIVED]
    assert inconnus == []


def test_tous_les_parametres_obligatoires_sont_couverts():
    requis = {n for n, p in _params().items()
              if p.default is inspect.Parameter.empty and n != "status_queue"}
    # les chemins de sortie sont dérivés, mais restent des champs du schéma
    manquants = requis - {f.key for f in schema.FIELDS} - _DERIVED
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
    assert d["print_pdf"] is True
    assert d["svg_pdf"] is False
    assert d["generate_agenda_html"] is False
    assert "generate_svg" not in d
    assert d["generate_stories"] is True
    assert d["generate_html"] is False
    assert set(d) == {f.key for f in schema.FIELDS}


def test_schema_for_js_serialisable():
    import json
    json.dumps(schema.schema_for_js())


# Champs dont le défaut diffère volontairement de config.yml : chemins rendus absolus par
# _load_cfg_defaults, chemins de sortie déduits du fichier d'entrée.
_PARITY_EXEMPT = {"cover_image", "ours_background_png", "logos_dir", "out_pdf", "out_svg_dir",
                  "stories_output_dir"}


def test_defauts_conformes_a_config_yml():
    from dataclasses import asdict

    from leTruc._helpers import _load_cfg_defaults, _project_defaults
    from misenpageur.misenpageur.config import Config
    data = asdict(Config.from_yaml(_project_defaults()["config"]))
    d = schema.build_defaults(_load_cfg_defaults())
    for f in schema.FIELDS:
        if not f.cfg or f.key in _PARITY_EXEMPT:
            continue
        v, found = data, True
        for p in f.cfg:
            if not isinstance(v, dict) or p not in v:
                found = False
                break
            v = v[p]
        if not found or v is None:
            continue
        exp, got = (v.lower(), str(d[f.key]).lower()) if isinstance(v, str) else (v, d[f.key])
        assert got == exp, f"{f.key}: schéma {d[f.key]!r} != config.yml {v!r}"


def test_logos_layout_accepte_optimise():
    assert "optimise" in schema.FIELDS_BY_KEY["logos_layout"].choices
