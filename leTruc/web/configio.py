# leTruc/web/configio.py
"""Export / import de la configuration sur des dictionnaires (format historique de config.json)."""
import json
import logging
import os
from dataclasses import asdict
from pathlib import Path

from . import schema

log = logging.getLogger(__name__)

SAME_AS_BODY = "(Identique au corps)"

# extras historiques "_xxx" → clé du schéma (écrits à l'export, prioritaires à l'import)
_EXTRAS = {
    "_input_file": "input_file", "_input_file_2": "input_file_2",
    "_split_pdf": "split_pdf", "_print_pdf": "print_pdf", "_generate_html": "generate_html",
    "_generate_agenda_html": "generate_agenda_html", "_svg_pdf": "svg_pdf",
    "_inline_images_enabled": "inline_images_enabled", "_inline_images_dir": "inline_images_dir",
    "_inline_images_scale": "inline_images_scale", "_inline_images_margin": "inline_images_margin",
    "_inline_images_auto_scale": "inline_images_auto_scale",
    "_date_grouping_enabled": "date_grouping_enabled", "_festival_in_date_header": "festival_in_date_header",
    "_summer_mode": "summer_mode", "_summer_separator_style": "summer_separator_style",
}
_PATH_TYPES = ("file", "savefile", "dir")


def _get(d: dict, path: tuple[str, ...]):
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return None, False
        d = d[p]
    return d, True


def _set(d: dict, path: tuple[str, ...], value) -> None:
    for p in path[:-1]:
        d = d.setdefault(p, {})
    d[path[-1]] = value


def _abs(p: str, config_dir: str) -> str:
    if not p or os.path.isabs(p):
        return p
    cand = os.path.join(config_dir, p)
    if os.path.exists(cand):
        return cand
    try:
        from leTruc._helpers import get_resource_path
        return os.path.join(get_resource_path("."), p)
    except Exception:
        return cand


def _cast(f: schema.Field, v):
    """Convertit une valeur numérique saisie en texte vers le type du schéma (sinon inchangée)."""
    try:
        if f.type == "float":
            return float(str(v).strip().replace(",", "."))
        if f.type == "int":
            return int(float(str(v).strip().replace(",", ".")))
    except (TypeError, ValueError):
        pass
    return v


def export_config(payload: dict, dest_path: str) -> None:
    from leTruc._helpers import _project_defaults
    from misenpageur.misenpageur.config import Config

    data = asdict(Config.from_yaml(_project_defaults()["config"]))
    for f in schema.FIELDS:
        if f.cfg and f.key in payload:
            _set(data, f.cfg, _cast(f, payload[f.key]))
    # champs à traitement particulier
    sep = payload.get("date_separator_type", "ligne")
    data.setdefault("date_line", {})["enabled"] = sep == "ligne"
    data.setdefault("date_box", {})["enabled"] = sep == "box"
    spacing = payload.get("date_spacing")
    if spacing is not None:
        data["date_spaceBefore"] = data["date_spaceAfter"] = float(spacing)
    dfn = payload.get("date_font_name", SAME_AS_BODY)
    data["date_font_name"] = None if dfn == SAME_AS_BODY else dfn
    data["generate_svg"] = bool(payload.get("print_pdf")) or bool(payload.get("svg_pdf"))
    data["skip_cover"] = not payload.get("generate_cover", True)
    data["input_file"] = payload.get("input_file", "")
    data["input_file_2"] = payload.get("input_file_2") or None
    # extras historiques
    for extra, key in _EXTRAS.items():
        if key in payload:
            data[extra] = payload[key]
    data["_abbreviations_enabled"] = dict(payload.get("abbreviations_enabled") or {})
    wp = payload.get("wordpress")
    if isinstance(wp, dict):
        data["_wordpress"] = _wordpress_safe(wp)

    Path(dest_path).parent.mkdir(parents=True, exist_ok=True)
    with open(dest_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False, default=str)


_WP_SAFE_KEYS = ("publish", "page_url", "status", "article", "article_url",
                 "anciens", "anciens_url", "anciens_status")


def _wordpress_safe(wp: dict) -> dict:
    """Options WordPress sans identifiant ni mot de passe."""
    return {k: wp[k] for k in _WP_SAFE_KEYS if k in wp}


def import_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        if path.lower().endswith(".json"):
            raw = json.load(fh)
        else:
            import yaml
            raw = yaml.safe_load(fh) or {}
    config_dir = os.path.dirname(os.path.abspath(path))
    out: dict = {}

    for f in schema.FIELDS:
        if not f.cfg:
            continue
        val, found = _get(raw, f.cfg)
        if found and val is not None:
            out[f.key] = _abs(val, config_dir) if (f.type in _PATH_TYPES and isinstance(val, str)) else val

    # ancienne valeur : « force » ; les boutons radio attendent « forced »
    if out.get("font_size_mode") == "force":
        out["font_size_mode"] = "forced"

    # traitements particuliers
    line, has_line = _get(raw, ("date_line", "enabled"))
    box, has_box = _get(raw, ("date_box", "enabled"))
    if has_line or has_box:
        out["date_separator_type"] = "ligne" if line else ("box" if box else "aucun")
    if "date_spaceBefore" in raw:
        out["date_spacing"] = raw["date_spaceBefore"]
    if "date_font_name" in raw:
        out["date_font_name"] = raw["date_font_name"] or SAME_AS_BODY
    if "skip_cover" in raw:
        out["generate_cover"] = not raw["skip_cover"]
    if raw.get("input_file"):
        out["input_file"] = _abs(raw["input_file"], config_dir)
    if raw.get("input_file_2"):
        out["input_file_2"] = _abs(raw["input_file_2"], config_dir)
    for extra, key in _EXTRAS.items():
        if extra in raw and raw[extra] is not None:
            v = raw[extra]
            f = schema.FIELDS_BY_KEY.get(key)
            out[key] = _abs(v, config_dir) if (f and f.type in _PATH_TYPES and isinstance(v, str)) else v
    # anciennes clés : « Fichiers HTML » créait les deux HTML ; generate_svg couvrait SVG normaux et impression
    if "_generate_agenda_html" not in raw and raw.get("_generate_html") is not None:
        out["generate_agenda_html"] = bool(raw["_generate_html"])
    if "_svg_pdf" not in raw and raw.get("generate_svg") is not None:
        out["svg_pdf"] = bool(raw["generate_svg"])
    if isinstance(raw.get("_abbreviations_enabled"), dict):
        out["abbreviations_enabled"] = raw["_abbreviations_enabled"]
    if isinstance(raw.get("_wordpress"), dict):
        out["wordpress"] = _wordpress_safe(raw["_wordpress"])
    return out
