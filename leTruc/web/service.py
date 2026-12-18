# leTruc/web/service.py
"""Logique de l'interface web : validation du payload, chemins, lancement du pipeline (sans UI)."""
import logging
import os
import queue
import threading
import traceback

from . import schema

log = logging.getLogger(__name__)

_OUT_KEYS = ("out_pdf", "out_html", "out_agenda_html", "out_svg_dir", "stories_output_dir")


def derive_paths(input_file: str) -> dict:
    from leTruc._helpers import _default_paths_from_input
    p = _default_paths_from_input(input_file)
    return {"out_pdf": p["pdf"], "out_html": p["html"], "out_agenda_html": p["agenda_html"],
            "out_svg_dir": p["svg_output_dir"], "stories_output_dir": p["stories_output"]}


_TEMPLATES = {"csv": "tapage_template.csv", "xlsx": "tapage_template.xlsx"}


def template_filename(kind: str) -> str:
    if kind not in _TEMPLATES:
        raise ValueError(f"Modèle inconnu : {kind}")
    return _TEMPLATES[kind]


def copy_template(kind: str, dest: str) -> None:
    """Copie le modèle de tableau embarqué (csv ou xlsx) vers dest, sans dialogue."""
    import importlib.resources as res
    data = res.files("biduleur.templates").joinpath(template_filename(kind)).read_bytes()
    with open(dest, "wb") as f:
        f.write(data)


def _coerce(field: schema.Field, value):
    """Convertit une valeur du payload ; lève ValueError (message lisible) si impossible."""
    t = field.type
    if t == "bool":
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "oui", "on")
        return bool(value)
    if t == "int":
        try:
            return int(str(value).strip().replace(",", ".").split(".")[0])
        except ValueError:
            raise ValueError("Nombre entier attendu.")
    if t == "float":
        try:
            return float(str(value).strip().replace(",", "."))
        except ValueError:
            raise ValueError("Nombre attendu (ex. 1,5).")
    if value is None:
        return ""
    return str(value).strip()


def build_pipeline_kwargs(payload: dict) -> tuple[dict, dict[str, str]]:
    """Valide et convertit le payload de la page en arguments de run_pipeline."""
    defaults = schema.build_defaults({})
    kwargs: dict = {}
    errors: dict[str, str] = {}
    for f in schema.FIELDS:
        raw = payload.get(f.key, defaults[f.key])
        if raw is None or (isinstance(raw, str) and raw.strip() == "" and f.type in ("int", "float")):
            raw = defaults[f.key]
        try:
            kwargs[f.key] = _coerce(f, raw)
        except ValueError as e:
            errors[f.key] = str(e)
    # cases de la page -> paramètres de run_pipeline
    svg_pdf = bool(kwargs.pop("svg_pdf", False))
    kwargs["generate_svg"] = bool(kwargs.get("print_pdf")) or svg_pdf  # les SVG d'impression suivent les fichiers d'impression
    kwargs["svg_for_pdf"] = svg_pdf
    if errors and not kwargs.get("input_file"):
        kwargs.setdefault("input_file", "")

    # chemins de sortie dérivés du fichier d'entrée quand ils sont vides
    inp = kwargs.get("input_file", "")
    if inp:
        derived = derive_paths(inp)
        for k in _OUT_KEYS:
            if not kwargs.get(k):
                kwargs[k] = derived[k]

    # champs obligatoires
    for f in schema.FIELDS:
        if f.required and not kwargs.get(f.key) and f.key not in errors:
            errors[f.key] = "Ce champ est obligatoire."
    if inp and not os.path.isfile(inp) and "input_file" not in errors:
        errors["input_file"] = "Fichier introuvable."
    if kwargs.get("summer_mode"):
        f2 = kwargs.get("input_file_2", "")
        if not f2:
            errors["input_file_2"] = "Le mode Bidul d'été demande un second fichier."
        elif not os.path.isfile(f2):
            errors["input_file_2"] = "Fichier introuvable."
    if kwargs.get("generate_cover") and kwargs.get("cover_image") and not os.path.isfile(kwargs["cover_image"]):
        errors["cover_image"] = "Image de couverture introuvable."

    # date_font_name : la page envoie déjà "(Identique au corps)" ; run_pipeline l'attend tel quel
    if isinstance(payload.get("abbreviations_enabled"), dict):
        kwargs["abbreviations_enabled"] = {str(k): bool(v) for k, v in payload["abbreviations_enabled"].items()}

    # année / mois / numéro du Bidul (écran ①) : validés ici, non persistés
    from . import issue
    ymn, issue_errors = issue.parse_values(payload.get("issue_year"), payload.get("issue_month"),
                                           payload.get("issue_number"))
    errors.update(issue_errors)
    if ymn and ymn[0] and ymn[1]:
        kwargs["issue_year"], kwargs["issue_month"] = ymn[0], ymn[1]

    wpd = payload.get("wordpress")
    if isinstance(wpd, dict) and "issue_number" in payload:
        wpd = dict(wpd, number=str(ymn[2]) if ymn and ymn[2] else "")  # le numéro du bloc WordPress est celui de l'écran ①
    if isinstance(wpd, dict) and (wpd.get("publish") or wpd.get("article") or wpd.get("anciens")):
        from . import wordpress_ui
        try:
            kwargs["wordpress_publish"], kwargs["wordpress_issue"] = wordpress_ui.collect(
                wpd, kwargs.get("cover_image", ""), save=False)
            kwargs["wordpress_options"] = wordpress_ui.options_for_debug(wpd)
        except Exception as e:  # ValueError, WordPressError (URL / identifiants invalides…)
            if (wpd.get("article") or wpd.get("anciens")) and "numéro du Bidul" in str(e):
                errors["issue_number"] = str(e)
            else:
                errors["wordpress"] = str(e)
    return kwargs, errors


def remember_wordpress(kwargs: dict) -> None:
    """Mémorise les identifiants WordPress, une fois la création réellement lancée."""
    from . import wordpress_ui
    for key in ("wordpress_publish", "wordpress_issue"):
        item = kwargs.get(key)
        if item and item.get("cfg") is not None:
            wordpress_ui.remember(item["cfg"])
            return


def list_outputs(kwargs: dict) -> list[dict]:
    """Sorties réellement présentes sur le disque après une création."""
    candidates = [("PDF", "out_pdf", "file", None), ("SVG", "out_svg_dir", "dir", "generate_svg"),
                  ("Stories", "stories_output_dir", "dir", "generate_stories"),
                  ("Agenda HTML", "out_agenda_html", "file", "generate_agenda_html"),
                  ("HTML", "out_html", "file", "generate_html")]
    out = []
    for label, key, kind, flag in candidates:
        path = kwargs.get(key)
        if flag and not kwargs.get(flag):
            continue
        if path and (os.path.isfile(path) if kind == "file" else os.path.isdir(path)):
            out.append({"label": label, "path": path, "kind": kind})
    return out


class RunManager:
    """Exécute run_pipeline dans un thread et relaie sa file de messages."""

    def __init__(self, runner=None):
        self._runner = runner
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._running = False
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        return self._running

    def stop(self) -> None:
        self._stop.set()

    def start(self, kwargs: dict, on_event) -> None:
        """Lance une création ; lève RuntimeError si une autre est déjà en cours (atomique)."""
        with self._lock:
            if self._running:
                raise RuntimeError("Une création est déjà en cours.")
            if self._runner is None:
                from leTruc._helpers import run_pipeline
                self._runner = run_pipeline
            self._stop.clear()
            self._running = True
            self._threads = [t for t in self._threads if t.is_alive()]  # purge des threads terminés
        q: queue.Queue = queue.Queue()

        def work():
            try:
                self._runner(q, stop_event=self._stop, **kwargs)
            except BaseException:  # y compris SystemExit : ne jamais mourir en silence
                log.exception("Échec du pipeline")
                q.put(("final", False, "Erreur inattendue :\n" + traceback.format_exc()))
            finally:
                # garantit un message final même si le runner s'est arrêté sans en envoyer
                # (le relais s'arrête au premier « final » : un doublon éventuel est ignoré)
                q.put(("final", False, "La création s'est terminée sans résultat. Consultez le journal."))

        def relay():
            try:
                while True:
                    msg = q.get()
                    kind = msg[0]
                    try:
                        if kind == "start":
                            on_event({"type": "start", "total": msg[1]})
                        elif kind == "status":
                            on_event({"type": "status", "text": msg[1], "step": msg[2]})
                        elif kind == "final":
                            self._running = False
                            on_event({"type": "final", "ok": bool(msg[1]), "message": msg[2]})
                            return
                    except Exception:
                        log.exception("Erreur d'envoi d'un événement à la page")
                        if kind == "final":
                            return
            finally:
                self._running = False

        threads = [threading.Thread(target=target, daemon=True) for target in (work, relay)]
        with self._lock:
            self._threads.extend(threads)
        for t in threads:
            t.start()
