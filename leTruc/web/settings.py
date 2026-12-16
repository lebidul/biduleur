"""Seul réglage mémorisé entre deux lancements : le thème clair/sombre."""
import json
import os
from pathlib import Path

_THEMES = ("dark", "light")


def _dir() -> Path:
    env = os.environ.get("LETRUC_SETTINGS_DIR")
    if env:
        return Path(env)
    return Path(os.environ.get("APPDATA", str(Path.home()))) / "leTruc"


def load_theme() -> str:
    try:
        t = json.loads((_dir() / "settings.json").read_text(encoding="utf-8")).get("theme")
        return t if t in _THEMES else "dark"
    except (OSError, ValueError):
        return "dark"


def save_theme(theme: str) -> None:
    if theme not in _THEMES:
        return
    d = _dir()
    d.mkdir(parents=True, exist_ok=True)
    (d / "settings.json").write_text(json.dumps({"theme": theme}), encoding="utf-8")
