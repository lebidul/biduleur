import pytest

from leTruc.web import wordpress_ui

PAGE = "https://exemple.fr/wp-admin/post.php?post=42&action=edit"


@pytest.fixture(autouse=True)
def _no_disk(monkeypatch):
    from publisher import wordpress as wp
    monkeypatch.setattr(wp, "save_config", lambda cfg, *a, **k: None)


def _wp(**over):
    d = {"publish": True, "page_url": PAGE, "status": "draft", "article": False, "number": "",
         "article_url": "", "anciens": False, "anciens_url": "", "anciens_status": "draft",
         "user": "bob", "password": "abcd efgh"}
    d.update(over)
    return d


def test_publier_agenda_seul():
    agenda, issue = wordpress_ui.collect(_wp(), "")
    assert agenda["status"] == "draft" and agenda["cfg"].page_id == 42
    assert issue is None


def test_rien_de_coche():
    assert wordpress_ui.collect(_wp(publish=False), "") == (None, None)


def test_numero_invalide():
    with pytest.raises(ValueError, match="numéro"):
        wordpress_ui.collect(_wp(article=True, number="abc"), "x.png")


def test_article_exige_la_couverture(tmp_path):
    with pytest.raises(ValueError, match="couverture"):
        wordpress_ui.collect(_wp(article=True, number="319"), str(tmp_path / "absente.png"))


def test_article_ok(tmp_path):
    cover = tmp_path / "c.png"
    cover.write_text("x")
    agenda, issue = wordpress_ui.collect(_wp(article=True, number="319"), str(cover))
    assert issue["number"] == 319 and issue["article"] is True


def test_options_sans_secret():
    out = wordpress_ui.options_for_debug(_wp())
    assert "user" not in out and "password" not in out and out["publish"] is True


def test_suggest_article_url():
    from publisher.wordpress_article import article_url
    url = wordpress_ui.suggest_article_url(PAGE, "319", "C:/x/202602_tapage_biduleur_Fevrier_2026.xlsx")
    assert url == article_url("https://exemple.fr", 2026, 2, 319)
    assert wordpress_ui.suggest_article_url(PAGE, "abc", "202602_x.xlsx") == ""
    assert wordpress_ui.suggest_article_url(PAGE, "319", "sans_mois.xlsx") == ""
