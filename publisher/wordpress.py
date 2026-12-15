"""Publication du fragment HTML de l'agenda sur WordPress (REST API).

Authentification : Basic (identifiant + mot de passe d'application).
Les identifiants sont lus dans ``publisher/wordpress_credentials.json`` (ignoré par git).
Le contenu est enveloppé dans un bloc Gutenberg « HTML personnalisé »
(``<!-- wp:html -->``). Le compte doit avoir le droit ``unfiltered_html``
(administrateur / éditeur hors multisite), sinon WordPress supprime
<script> et <style> ; on le détecte en relisant le contenu enregistré.
"""
from __future__ import annotations

import base64
import json
import logging
import re
import socket
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

log = logging.getLogger(__name__)

CREDENTIALS_PATH = Path(__file__).parent / "wordpress_credentials.json"
DEFAULT_SITE_URL = "https://www.lebidul.com"
DEFAULT_PAGE_ID = 5
MARKER_START = "<!-- bdl-agenda:start -->"
MARKER_END = "<!-- bdl-agenda:end -->"
STATUSES = ("draft", "publish")
_USER_AGENT = "Mozilla/5.0 (compatible; LeTruc/1.10)"
_TIMEOUT = 60


class WordPressError(Exception):
    """Erreur de publication ; ``kind`` : config, auth, forbidden, not_found, filtered, network, http."""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind


@dataclass
class WordPressConfig:
    site_url: str = DEFAULT_SITE_URL
    username: str = ""
    app_password: str = ""
    page_id: int = 0

    def validate(self) -> None:
        if not self.site_url.strip().lower().startswith(("http://", "https://")):
            raise WordPressError("config", "L'URL du site doit commencer par https://")
        if not self.username.strip() or not self.app_password.strip():
            raise WordPressError("config", "Identifiant et mot de passe d'application obligatoires.")
        if int(self.page_id or 0) <= 0:
            raise WordPressError("config", "L'ID de la page WordPress est obligatoire (nombre > 0).")


@dataclass
class PublishResult:
    page_id: int
    status: str
    link: str
    modified: str


def page_edit_url(site_url: str, page_id: int) -> str:
    return f"{site_url.rstrip('/')}/wp-admin/post.php?post={int(page_id)}"


def parse_page_url(url: str) -> tuple[str, int]:
    """URL d'édition WordPress (``…/wp-admin/post.php?post=5&action=edit``) -> (site, id)."""
    parts = urlsplit(url.strip())
    ids = parse_qs(parts.query).get("post", [])
    if parts.scheme not in ("http", "https") or not parts.netloc or not ids or not ids[0].isdigit():
        raise WordPressError("config", "URL de la page invalide : attendu "
                                       "https://…/wp-admin/post.php?post=<ID>")
    return f"{parts.scheme}://{parts.netloc}", int(ids[0])


# ------------------------------------------------------------ identifiants
def load_config(path: Path = CREDENTIALS_PATH) -> WordPressConfig:
    """Lit le fichier local ; renvoie une config vide si absent ou illisible."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return WordPressConfig(
            site_url=str(data.get("site_url") or DEFAULT_SITE_URL),
            username=str(data.get("username") or ""),
            app_password=str(data.get("app_password") or ""),
            page_id=int(data.get("page_id") or 0),
        )
    except FileNotFoundError:
        return WordPressConfig()
    except (OSError, ValueError, TypeError) as e:
        log.warning("Fichier d'identifiants WordPress illisible (%s) : %s", path, e)
        return WordPressConfig()


def save_config(cfg: WordPressConfig, path: Path = CREDENTIALS_PATH) -> None:
    Path(path).write_text(json.dumps(asdict(cfg), indent=2, ensure_ascii=False), encoding="utf-8")


# --------------------------------------------------------------- contenu
def wrap_html_block(fragment: str) -> str:
    return f"<!-- wp:html -->\n{fragment}\n<!-- /wp:html -->"


def replace_between_markers(existing: str, fragment: str) -> str:
    """Remplace ce qui se trouve entre les deux marqueurs, le reste de la page est conservé."""
    start, end = existing.find(MARKER_START), existing.find(MARKER_END)
    if start < 0 or end < 0 or end < start:
        raise WordPressError(
            "config",
            f"Marqueurs introuvables dans la page : ajoutez {MARKER_START} et {MARKER_END} "
            "(dans un bloc HTML personnalisé) à l'endroit de l'agenda.")
    return existing[:start + len(MARKER_START)] + "\n" + fragment + "\n" + existing[end:]


def _was_filtered(sent: str, saved: str) -> bool:
    """WordPress a retiré <script>/<style> : le compte n'a pas unfiltered_html."""
    return any(f"<{tag}" in sent and f"<{tag}" not in saved for tag in ("script", "style"))


# ----------------------------------------------------------------- HTTP
def _call(cfg: WordPressConfig, method: str, path: str, body: dict | None = None, query: str = "",
          raw: bytes | None = None, headers: dict | None = None) -> dict:
    """Appel REST ``/wp-json/wp/v2/<path>`` : JSON (``body``) ou octets bruts (``raw``, téléversement)."""
    url = f"{cfg.site_url.rstrip('/')}/wp-json/wp/v2/{path}{query}"
    token = base64.b64encode(f"{cfg.username}:{cfg.app_password}".encode("utf-8")).decode("ascii")
    all_headers = {"Authorization": f"Basic {token}", "User-Agent": _USER_AGENT, "Accept": "application/json"}
    data = raw
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        all_headers["Content-Type"] = "application/json; charset=utf-8"
    all_headers.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=all_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise _map_http_error(e, f"{method} {path}") from None
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
        reason = getattr(e, "reason", e)
        raise WordPressError("network", f"Site injoignable ({reason}). Vérifiez la connexion et l'URL.") from None
    except ValueError:
        raise WordPressError("http", "Réponse inattendue du site (JSON invalide) : "
                                     "l'URL est-elle bien celle du site WordPress ?") from None


def _request(cfg: WordPressConfig, method: str, route: str, body: dict | None = None,
             query: str = "") -> dict:
    """Appel sur la page de l'agenda (``cfg.page_id``)."""
    return _call(cfg, method, f"pages/{int(cfg.page_id)}{route}", body=body, query=query)


def _map_http_error(e: urllib.error.HTTPError, where: str = "") -> WordPressError:
    body = ""
    try:
        body = e.read().decode("utf-8", "replace")
        payload = json.loads(body)
        code, msg = str(payload.get("code", "")), str(payload.get("message", ""))
    except (ValueError, AttributeError):
        code, msg = "", ""
    detail = f" [{code}] {msg}".rstrip() if (code or msg) else ""
    if not detail and body.strip():  # réponse non JSON : pare-feu / serveur web
        text = re.sub(r"<[^>]+>", " ", body)
        detail = " Réponse : " + " ".join(text.split())[:200]
    if where:
        detail += f" (requête : {where})"
    if code == "itsec_rest_api_access_restricted":
        return WordPressError("auth", "Accès REST refusé par Solid Security : vérifiez que l'identifiant et le "
                                      "mot de passe d'application sont corrects, et que l'API REST n'est pas "
                                      f"restreinte aux utilisateurs connectés.{detail}")
    if e.code == 401:
        return WordPressError("auth", "Identifiant ou mot de passe d'application refusé (401). Les mots de passe "
                                      f"d'application sont-ils activés (Wordfence) ?{detail}")
    if e.code == 403:
        return WordPressError("forbidden", "Droits insuffisants ou requête bloquée (403) : le compte doit pouvoir "
                                           f"modifier cette page ; sinon vérifiez Wordfence / le pare-feu.{detail}")
    if e.code == 404:
        return WordPressError("not_found", f"Page introuvable (404) : vérifiez l'ID de la page et l'URL.{detail}")
    return WordPressError("http", f"Erreur HTTP {e.code}.{detail}")


# ------------------------------------------------------------ publication
def publish_agenda(fragment: str, cfg: WordPressConfig, status: str = "draft",
                   use_markers: bool = False) -> PublishResult:
    """Envoie le fragment sur la page ``cfg.page_id``.

    use_markers : ne remplace que le bloc situé entre ``MARKER_START`` et ``MARKER_END``.
    status      : « draft » (défaut) ou « publish ». Attention : « draft » sur une page déjà
                  publiée la repasse en brouillon.
    """
    cfg.validate()
    if status not in STATUSES:
        raise WordPressError("config", f"Statut invalide : {status!r}")
    if not fragment.strip():
        raise WordPressError("config", "Le fragment HTML de l'agenda est vide.")

    if use_markers:
        current = _request(cfg, "GET", "", query="?context=edit&_fields=content")
        raw = (current.get("content") or {}).get("raw")
        if raw is None:
            raise WordPressError("forbidden", "Contenu brut illisible : le compte n'a pas le droit de modifier la page.")
        content = replace_between_markers(raw, fragment)
    else:
        content = wrap_html_block(fragment)

    log.info("Publication WordPress : page %s, statut %s, marqueurs=%s", cfg.page_id, status, use_markers)
    result = _request(cfg, "POST", "", body={"content": content, "status": status},
                      query="?context=edit")
    saved = (result.get("content") or {}).get("raw", "")
    if _was_filtered(fragment, saved):
        raise WordPressError("filtered", "WordPress a supprimé les balises <script>/<style> : ce compte n'a pas le "
                                         "droit « unfiltered_html » (utilisez un administrateur ou un éditeur, "
                                         "hors multisite). Le contenu enregistré est incomplet.")
    return PublishResult(page_id=int(result.get("id", cfg.page_id)), status=str(result.get("status", status)),
                         link=str(result.get("link", "")), modified=str(result.get("modified", "")))


def redact(text: str, cfg: WordPressConfig) -> str:
    """Retire le mot de passe d'un message avant affichage ou journalisation."""
    return re.sub(re.escape(cfg.app_password), "***", text) if cfg.app_password else text
