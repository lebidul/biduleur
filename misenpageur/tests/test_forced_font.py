"""La taille de police forcée dans l'interface est bien appliquée au PDF."""
from pathlib import Path

import pytest

from leTruc.web import configio, schema
from misenpageur.misenpageur.config import Config
from misenpageur.misenpageur.layout import Layout
from misenpageur.misenpageur.pdfbuild import build_pdf

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "misenpageur" / "config.yml"


# la valeur envoyée par l'interface, et celle des anciens fichiers de config
@pytest.mark.parametrize("mode", [schema.FIELDS_BY_KEY["font_size_mode"].choices[1], "force"])
def test_taille_forcee(tmp_path, mode):
    cfg = Config.from_yaml(str(CFG))
    cfg.skip_cover = True
    cfg.font_size_mode, cfg.font_size_forced = mode, 8.0
    layout = Layout.from_yaml(str(ROOT / "misenpageur" / "layout.yml"))
    paras = ["Vendredi 29", "❑ <strong>ARTISTE</strong>, Le Zoo, 21h"]
    report = build_pdf(str(ROOT), cfg, layout, str(tmp_path / "t.pdf"), str(CFG), paras)
    assert report["font_size_main"] == 8.0


def test_import_ancienne_config(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"font_size_mode": "force"}', encoding="utf-8")
    assert configio.import_config(str(path))["font_size_mode"] == "forced"
