"""Le résumé signale le contenu qui ne tient pas dans les pages."""
from leTruc._helpers import _overflow_lines


def test_tout_tient():
    assert _overflow_lines({"unused_paragraphs": 0}, "forced") == []
    assert _overflow_lines({}, "auto") == []


def test_taille_forcee():
    (line,) = _overflow_lines({"unused_paragraphs": 12}, "forced")
    assert line.startswith("⚠") and "12 paragraphes" in line and "taille forcée" in line


def test_mode_auto():
    (line,) = _overflow_lines({"unused_paragraphs": 1}, "auto")
    assert line.startswith("⚠") and "1 paragraphe " in line and "forcée" not in line
