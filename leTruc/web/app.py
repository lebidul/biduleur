# leTruc/web/app.py
"""Fenêtre pywebview de Le Truc : classe Api (appelée depuis le JS) et point d'entrée main()."""
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

from . import schema, service, settings
from .errors import explain_error
from .inputcheck import check_input_file

log = logging.getLogger(__name__)
_WEB = Path(__file__).parent / "index.html"
_INPUT_EXTS = {".xlsx", ".xls", ".csv"}
_FALLBACK_VERSION = "2.0.1"  # aligné sur l'en-tête de RELEASE_NOTES.md


def _app_version() -> str:
    try:  # leTruc/_version.py est généré par la CI de release
        from leTruc._version import __version__
        return str(__version__)
    except Exception:
        return _FALLBACK_VERSION


_VERSION = _app_version()


def _window():
    import webview
    return webview.windows[0]


def _js(call: str, *args) -> None:
    """Appelle une fonction globale de la page (sûr depuis n'importe quel thread)."""
    try:
        _window().evaluate_js(f"window.{call}(" + ", ".join(json.dumps(a) for a in args) + ")")
    except Exception:
        log.exception("evaluate_js(%s) a échoué", call)


class Api:
    """Méthodes appelées depuis le JS (window.pywebview.api.*)."""

    def __init__(self):
        self._run = service.RunManager()
        self._last_kwargs: dict = {}

    # ---- état initial ----
    def get_state(self) -> dict:
        try:
            from leTruc._helpers import _load_cfg_defaults
            cfg_defaults = _load_cfg_defaults()
        except Exception:
            log.exception("Défauts de config.yml illisibles")
            cfg_defaults = {}
        try:
            from misenpageur.misenpageur.font_discovery import get_available_font_names
            fonts = list(get_available_font_names())
        except Exception:
            fonts = []
        if not fonts:
            fonts = ["Arial", "Arial Narrow", "Courier New", "Helvetica", "Times New Roman"]
        try:
            from misenpageur.misenpageur.abbreviations import get_default_abbreviations
            abbreviations = {k: {"description": v.get("description", k), "enabled": bool(v.get("enabled", False))}
                             for k, v in get_default_abbreviations().items() if isinstance(v, dict)}
        except Exception:
            abbreviations = {}
        return {"version": _VERSION, "schema": schema.schema_for_js(), "groups": schema.GROUPS,
                "defaults": schema.build_defaults(cfg_defaults), "theme": settings.load_theme(),
                "fonts": fonts, "abbreviations": abbreviations}

    def set_theme(self, theme: str) -> None:
        settings.save_theme(theme)

    # ---- fichier d'entrée ----
    def check_input(self, path: str) -> dict:
        r = check_input_file(path)
        return {"ok": r.ok, "message": r.message, "event_count": r.event_count}

    def derive_paths(self, input_file: str) -> dict:
        return service.derive_paths(input_file)

    # ---- dialogues natifs ----
    def choose_file(self, kind: str = "any") -> str | None:
        import webview
        types = {"input": ("Tableaux (*.xlsx;*.xls;*.csv)",), "image": ("Images (*.png;*.jpg;*.jpeg)",),
                 "svg": ("SVG (*.svg)",), "any": ("Tous les fichiers (*.*)",)}[kind if kind in
                                                                               ("input", "image", "svg") else "any"]
        res = _window().create_file_dialog(webview.OPEN_DIALOG, file_types=types)
        return res[0] if res else None

    def choose_dir(self) -> str | None:
        import webview
        res = _window().create_file_dialog(webview.FOLDER_DIALOG)
        return res[0] if res else None

    def choose_save(self, default_name: str = "") -> str | None:
        import webview
        res = _window().create_file_dialog(webview.SAVE_DIALOG, save_filename=default_name)
        if not res:
            return None
        return res if isinstance(res, str) else res[0]

    def get_image_preview(self, path: str, max_px: int = 160) -> str:
        import base64
        import io
        try:
            from PIL import Image
            with Image.open(path) as im:
                im.thumbnail((max_px, max_px))
                buf = io.BytesIO()
                im.convert("RGB").save(buf, "PNG")
            return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        except Exception:
            return ""

    def get_logo(self, max_px: int = 128) -> str:
        """Logo des Arts Services (data URL PNG, transparence conservée) ; chaîne vide si introuvable."""
        import base64
        import io
        try:
            from PIL import Image
            path = Path(__file__).resolve().parents[2] / "misenpageur" / "assets" / "icons" / "logo-les-arts-services.png"
            with Image.open(path) as im:
                im.thumbnail((max_px, max_px))
                buf = io.BytesIO()
                im.convert("RGBA").save(buf, "PNG")
            return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        except Exception:
            return ""

    # ---- config ----
    def import_config(self) -> dict | None:
        import webview
        from . import configio
        res = _window().create_file_dialog(webview.OPEN_DIALOG,
                                           file_types=("Configuration (*.json;*.yml;*.yaml)",))
        if not res:
            return None
        try:
            return {"values": configio.import_config(res[0])}
        except Exception as e:
            log.exception("Import de config impossible")
            return {"error": f"Impossible de lire ce fichier de configuration : {e}"}

    def export_config(self, payload: dict) -> dict | None:
        import webview
        from . import configio
        res = _window().create_file_dialog(webview.SAVE_DIALOG, save_filename="config.json")
        if not res:
            return None
        dest = res if isinstance(res, str) else res[0]
        try:
            configio.export_config(payload, dest)
            return {"ok": True, "path": dest}
        except Exception as e:
            log.exception("Export de config impossible")
            return {"ok": False, "error": str(e)}

    # ---- WordPress ----
    def get_wordpress_state(self) -> dict:
        """Identifiants mémorisés (le mot de passe n'est jamais renvoyé à la page)."""
        from publisher.wordpress_anciens import DEFAULT_ANCIENS_URL
        state = {"user": "", "password_saved": False, "page_url": "", "anciens_url": DEFAULT_ANCIENS_URL}
        try:
            from publisher import wordpress as wp
            cfg = wp.load_config()
            state["user"] = cfg.username
            state["password_saved"] = bool(cfg.app_password)
            state["page_url"] = wp.page_edit_url(cfg.site_url, cfg.page_id or wp.DEFAULT_PAGE_ID)
        except Exception:
            log.warning("Lecture des identifiants WordPress impossible")
        return state

    def derive_issue(self, input_file: str, summer_mode: bool = False) -> dict:
        """Année, mois et numéro du Bidul déduits du nom du fichier d'entrée."""
        from . import issue
        return issue.derive_issue(input_file, bool(summer_mode))

    def issue_number(self, year, month) -> str:
        """Numéro du Bidul pour (année, mois) saisis ; "" si invalides."""
        from . import issue
        ymn, errs = issue.parse_values(year, month, "")
        return str(issue.issue_number(ymn[0], ymn[1])) if ymn and ymn[0] and ymn[1] else ""

    def default_title(self, year, month, summer_mode: bool = False) -> str:
        """Titre par défaut du poster (« Le Bidul decembre 2026 »)."""
        from . import issue
        return issue.default_title(year, month, bool(summer_mode))

    def suggest_article_url(self, page_url: str, number: str, input_file: str = "", year=None, month=None) -> str:
        """URL conventionnelle de l'article du mois (année / mois de l'écran ① si fournis)."""
        from . import wordpress_ui
        return wordpress_ui.suggest_article_url(page_url, number, input_file, year, month)

    def get_user_guide(self) -> str:
        try:
            from .guide import get_guide
            return get_guide()
        except Exception:
            log.exception("Guide utilisateur indisponible")
            return "Le guide utilisateur est indisponible."

    # ---- création ----
    def start_run(self, payload: dict) -> dict:
        if self._run.running:
            return {"ok": False, "error": "Une création est déjà en cours."}
        kwargs, errors = service.build_pipeline_kwargs(payload)
        if errors:
            return {"ok": False, "errors": errors}
        run_kwargs = dict(kwargs)  # propre à cette création (pas d'état partagé)
        total = {"n": 0}

        def on_event(ev: dict) -> None:
            if ev["type"] == "start":
                total["n"] = ev["total"]
                _js("onProgress", 0, ev["total"], "Démarrage…")
            elif ev["type"] == "status":
                _js("onProgress", ev["step"], total["n"], ev["text"])
            else:
                ex = explain_error(None if ev["ok"] else ev["message"])
                outputs = service.list_outputs(run_kwargs) if ev["ok"] else []
                _js("onDone", ev["ok"], ev["message"], outputs, ex.headline, ex.detail)

        try:
            self._run.start(kwargs, on_event)
        except RuntimeError as e:
            return {"ok": False, "error": str(e)}
        self._last_kwargs = run_kwargs
        service.remember_wordpress(kwargs)  # seulement une fois la création réellement lancée
        return {"ok": True}

    def stop_run(self) -> None:
        self._run.stop()

    def download_template(self, kind: str) -> dict:
        """Enregistre le modèle CSV/XLSX embarqué à l'emplacement choisi par l'utilisateur."""
        try:
            name = service.template_filename(kind)
            dest = self.choose_save(name)
            if not dest:
                return {"ok": False, "cancelled": True}
            service.copy_template(kind, dest)
            return {"ok": True, "path": dest}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "message": f"Impossible d'enregistrer le modèle : {e}"}

    def open_path(self, path: str) -> None:
        if not path or not os.path.exists(path):
            return
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa: S606 - chemin choisi par l'utilisateur / produit par le pipeline
        else:
            subprocess.Popen(["xdg-open", path])


def _dropped_paths(event: dict) -> list[str]:
    files = (event or {}).get("dataTransfer", {}).get("files", []) or []
    return [f["pywebviewFullPath"] for f in files
            if f.get("pywebviewFullPath") and Path(f["pywebviewFullPath"]).suffix.lower() in _INPUT_EXTS]


def main() -> int:
    try:
        import webview
    except ImportError:
        print("pywebview n'est pas installé : pip install pywebview", file=sys.stderr)
        return 1
    api = Api()
    window = webview.create_window("Le Truc", str(_WEB), js_api=api, width=1000, height=820)

    def _wire_drop(*_):
        from webview.dom import DOMEventHandler
        for zone in ("drop", "drop2"):
            el = window.dom.get_element("#" + zone)
            if el is None:
                continue

            def handler(event, zone=zone):
                paths = _dropped_paths(event)
                if paths:
                    _js("onFilesDropped", zone, paths)

            el.on("drop", DOMEventHandler(handler, prevent_default=True))

    window.events.loaded += _wire_drop
    webview.start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
