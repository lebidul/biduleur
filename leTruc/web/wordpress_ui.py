# leTruc/web/wordpress_ui.py
"""Validation des options WordPress de la page (équivalent de leTruc/wordpress_panel.collect_wordpress, sans Tk)."""
import logging
import os

from publisher import wordpress as wp
from publisher.wordpress_anciens import parse_page_ref

log = logging.getLogger(__name__)


def options_for_debug(w: dict) -> dict:
    """Options sans identifiant ni mot de passe (pour le config.json de debug)."""
    from .configio import _wordpress_safe
    return _wordpress_safe(w)


def remember(cfg) -> None:
    """Mémorise les identifiants WordPress (échec non bloquant)."""
    try:
        wp.save_config(cfg)
    except OSError as e:
        log.warning("Identifiants WordPress non mémorisés : %s", e)


def _host(url: str) -> str:
    """Hôte normalisé (minuscules, sans « www. » ni port par défaut) pour comparer deux sites."""
    from urllib.parse import urlsplit
    h = (urlsplit(str(url).strip()).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def _resolve_credentials(site_url: str, user: str, password: str) -> tuple[str, str]:
    """Complète identifiant / mot de passe vides avec ceux mémorisés, jamais mélangés ni pour un autre site."""
    saved = wp.load_config()
    same_site = bool(saved.username and saved.app_password) and _host(saved.site_url) == _host(site_url)
    if not same_site:
        if saved.username and saved.app_password:
            raise ValueError("Les identifiants mémorisés appartiennent à un autre site WordPress : "
                             "saisissez l'identifiant et le mot de passe d'application de ce site.")
        raise ValueError("Identifiant et mot de passe d'application obligatoires.")
    if not user and not password:
        return saved.username, saved.app_password
    if user and not password:
        if user != saved.username:
            raise ValueError("L'identifiant saisi diffère de celui mémorisé : "
                             "saisissez aussi son mot de passe d'application.")
        return user, saved.app_password
    # mot de passe saisi, identifiant vide : on garde l'identifiant mémorisé du même site
    return saved.username, password


def collect(w: dict, cover_image: str, save: bool = True) -> tuple[dict | None, dict | None]:
    """Renvoie (agenda, numéro) ; None si non coché. Lève une exception avec un message lisible."""
    if not (w.get("publish") or w.get("article") or w.get("anciens")):
        return None, None
    site_url, page_id = wp.parse_page_url(str(w.get("page_url", "")))
    user = str(w.get("user", "")).strip()
    password = str(w.get("password", "")).strip()
    if not user or not password:
        user, password = _resolve_credentials(site_url, user, password)
    cfg = wp.WordPressConfig(site_url, user, password, page_id)
    cfg.validate()
    issue = None
    if w.get("article") or w.get("anciens"):
        number = str(w.get("number", "")).strip()
        if not number.isdigit() or int(number) <= 0:
            raise ValueError("Le numéro du Bidul doit être un nombre (ex. 319).")
        if not cover_image or not os.path.isfile(cover_image):
            raise ValueError("L'article / les anciens numéros nécessitent la photo de couverture.")
        anciens = None
        if w.get("anciens"):
            parse_page_ref(str(w.get("anciens_url", "")))
            anciens = {"url": str(w["anciens_url"]).strip(), "status": w.get("anciens_status", "draft")}
        slug = None
        if w.get("article"):
            from publisher.wordpress_article import slug_from_url
            slug = slug_from_url(str(w.get("article_url", ""))) or None
        issue = {"cfg": cfg, "number": int(number), "article": bool(w.get("article")), "anciens": anciens,
                 "slug": slug}
    if save:
        remember(cfg)
    agenda = {"cfg": cfg, "status": w.get("status", "draft")} if w.get("publish") else None
    return agenda, issue


def suggest_article_url(page_url: str, number: str, input_file: str = "", year=None, month=None) -> str:
    """URL conventionnelle de l'article (même règle que wordpress_panel._autofill_article_url) ; "" si impossible."""
    number = str(number).strip()
    if not (number.isdigit() and int(number) > 0):
        return ""
    try:
        from biduleur.agenda_table import _year_month
        from publisher.wordpress_article import article_url
        try:
            site_url = wp.parse_page_url(page_url)[0]
        except Exception:
            site_url = wp.load_config().site_url or wp.DEFAULT_SITE_URL
        if year and month:  # champs Année / Mois de l'écran ①
            year, month = int(year), int(month)
        else:
            year, month = _year_month(str(input_file).strip())
        return article_url(site_url or wp.DEFAULT_SITE_URL, year, month, int(number))
    except Exception:
        return ""
