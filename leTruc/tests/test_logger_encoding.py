import io
import logging
import sys

from misenpageur import logger


def test_log_avec_emoji_sur_console_cp1252_ne_leve_pas(monkeypatch, tmp_path):
    """Regression exe Windows : un emoji dans un log tuait le pipeline sur une console cp1252."""
    raw = io.BytesIO()
    fake = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", fake)
    monkeypatch.setattr(sys, "stderr", io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict"))
    logger.setup_logger(str(tmp_path))
    try:
        logging.getLogger("x").info("✅ Canvas PDF initialisé")
    finally:
        logger.shutdown_logger()
    assert "Canvas PDF" in (tmp_path / "execution.log").read_text(encoding="utf-8")


def test_setup_logger_sans_stdout(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    logger.setup_logger(str(tmp_path))
    try:
        logging.getLogger("x").info("✅ ok")
    finally:
        logger.shutdown_logger()
    assert "ok" in (tmp_path / "execution.log").read_text(encoding="utf-8")
