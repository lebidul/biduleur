import pytest

from leTruc.web import issue, service, wordpress_ui
from leTruc.web.app import Api


def test_parse_filename():
    assert issue.parse_filename("C:/x/202601_tapage_biduleur_Janvier_2026.xlsx") == (2026, 1)
    assert issue.parse_filename("inconnu.xlsx") is None
    assert issue.parse_filename("") is None


@pytest.mark.parametrize("y,m,n", [(2026, 1, 309), (2026, 3, 311), (2025, 12, 308), (2025, 10, 306),
                                   (2026, 12, 319), (2024, 5, 291), (2024, 7, 293),
                                   (2025, 7, 304), (2025, 8, 304), (2025, 9, 305)])
def test_issue_number_references(y, m, n):
    assert issue.issue_number(y, m) == n


def test_summer_issue_shares_one_number():
    assert issue.issue_number(2026, 7) == issue.issue_number(2026, 8)
    assert issue.issue_number(2026, 9) == issue.issue_number(2026, 8) + 1
    assert issue.issue_number(2026, 7) == issue.issue_number(2026, 6) + 1


def test_derive_issue():
    d = Api().derive_issue("202612_tapage_biduleur_Decembre_2026.xlsx", False)
    assert d == {"year": 2026, "month": 12, "number": 319}
    assert Api().derive_issue("zzz.xlsx") == {"year": "", "month": "", "number": ""}
    assert Api().derive_issue("202607_x.xlsx", True)["number"] == 315


def test_issue_number_api():
    assert Api().issue_number("2026", "12") == "319"
    assert Api().issue_number("abc", "12") == ""
    assert Api().issue_number("", "") == ""


def test_default_title():
    assert issue.default_title(2026, 12) == "Le Bidul decembre 2026"
    assert issue.default_title(2026, 7, True) == "Le Bidul juillet-aout 2026"
    assert issue.default_title(2026, 12, True) == "Le Bidul decembre 2026 - janvier 2027"
    assert issue.default_title("", "") == "" and issue.default_title(2026, 13) == ""


def test_validation_errors():
    ok, errs = issue.parse_values("2026", "12", "319")
    assert ok == (2026, 12, 319) and not errs
    _, errs = issue.parse_values("26", "13", "0")
    assert set(errs) == {"issue_year", "issue_month", "issue_number"}
    _, errs = issue.parse_values("2026", "x", "-3")
    assert set(errs) == {"issue_month", "issue_number"}
    ok, errs = issue.parse_values("", "", "")
    assert not errs


def test_pipeline_payload_reports_issue_errors(tmp_path):
    f = tmp_path / "202601_x.csv"; f.write_text("a")
    _, errors = service.build_pipeline_kwargs({"input_file": str(f), "poster_title": "t", "issue_month": "13"})
    assert "issue_month" in errors


def test_wordpress_number_comes_from_issue(tmp_path):
    f = tmp_path / "202601_x.csv"; f.write_text("a")
    _, errors = service.build_pipeline_kwargs({
        "input_file": str(f), "poster_title": "t", "issue_number": "",
        "wordpress": {"article": True, "page_url": "https://e.fr/wp-admin/post.php?post=1&action=edit",
                      "user": "u", "password": "p", "number": "12"}})
    assert "issue_number" in errors


def test_suggest_url_uses_fields_not_filename():
    page = "https://exemple.fr/wp-admin/post.php?post=42&action=edit"
    u = wordpress_ui.suggest_article_url(page, "319", "sans_date.xlsx", 2026, 12)
    assert "319" in u and "2026" in u
    assert wordpress_ui.suggest_article_url(page, "319", "sans_date.xlsx") == ""
