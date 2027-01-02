# -*- coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from PIL import ImageDraw

from biduleur.format_utils import _prettify_agenda_html
from misenpageur.misenpageur.config import StoryConfig
from misenpageur.misenpageur.image_builder import (
    _STORY_BULLETS, _chain_height, _create_story_agenda, _group_agenda_days)

PARAS = ["Mercredi 13", "❑ Festival", "{{SUBVENUE}}Lieu", "{{SUBEV2}}9h : spectacle", "{{SUBEV}}isolé"]


def test_niveaux_des_stories():
    assert _group_agenda_days(PARAS) == [
        ("MERCREDI 13", [(1, "Festival"), (2, "Lieu"), (3, "9h : spectacle"), (2, "isolé")])
    ]


def test_chaine_d_en_tetes():
    items = [("event", [], 10, 1), ("event", [], 20, 2), ("event", [], 30, 3), ("event", [], 40, 2)]
    assert _chain_height(items, 0) == 60
    assert _chain_height(items, 1) == 50
    assert _chain_height(items, 2) == 30


def test_generation_des_stories(tmp_path):
    cfg = StoryConfig(output_dir=str(tmp_path))
    assert _create_story_agenda(cfg, PARAS) == 1
    assert (tmp_path / "story_agenda_01.png").is_file()


def _glyph(font, char):
    mask = font.getmask(char)
    return mask.size, bytes(mask)


def test_puces_des_stories_sans_glyphe_manquant(tmp_path, monkeypatch):
    drawn = {}
    original = ImageDraw.ImageDraw.text

    def spy(self, xy, text, *args, **kwargs):
        if text in _STORY_BULLETS.values():
            drawn[text] = kwargs["font"]
        return original(self, xy, text, *args, **kwargs)

    monkeypatch.setattr(ImageDraw.ImageDraw, "text", spy)
    # Bahnschrift (police des stories du Bidul) n'a pas de « □ »
    _create_story_agenda(StoryConfig(output_dir=str(tmp_path), agenda_font_name="Bahnschrift"), PARAS)

    assert set(drawn) == set(_STORY_BULLETS.values())
    for bullet, font in drawn.items():
        # U+FFFF n'existe dans aucune police : son dessin est celui du glyphe manquant
        assert _glyph(font, bullet) != _glyph(font, "\uffff"), f"puce {bullet!r} absente de la police"


def test_agenda_html_sans_marqueur():
    body = "".join(f"<p>{p}</p>" for p in PARAS)
    out = _prettify_agenda_html(body)
    assert "{{" not in out and "▸" in out and "•" in out
