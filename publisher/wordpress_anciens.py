"""Mise à jour de la page « Les anciens numéros » : galerie de couvertures avec lien vers le PDF.

Ajoute une image à la fin de la galerie (``<!-- wp:gallery -->``) et son identifiant dans l'attribut
``ids``. Chaque bloc ajouté porte la classe ``bidul-<numéro>`` : un numéro déjà présent n'est jamais
ajouté deux fois. Le contenu précédent est sauvegardé en local avant chaque modification.
"""
from __future__ import annotations

import logging
import re
from dataclasses import replace
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from publisher.wordpress import PublishResult, WordPressConfig, WordPressError, _call

log = logging.getLogger(__name__)

DEFAULT_ANCIENS_URL = "https://www.lebidul.com/les-anciens-numeros/"
BACKUP_DIR = Path(__file__).parent / "output" / "wordpress_backups"
_GALLERY_END = "<!-- /wp:gallery -->"


def parse_page_ref(url: str) -> tuple[str, int | None, str | None]:
    """URL d'une page -> (site, id, slug) : ``…/wp-admin/post.php?post=5`` ou ``…/les-anciens-numeros/``."""
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise WordPressError("config", "URL de la page des anciens numéros invalide.")
    site = f"{parts.scheme}://{parts.netloc}"
    ids = parse_qs(parts.query).get("post", [])
    if ids and ids[0].isdigit():
        return site, int(ids[0]), None
    slug = [p for p in parts.path.split("/") if p][-1:] 
    if not slug or slug[0].endswith(".php"):
        raise WordPressError("config", "URL invalide : attendu https://…/les-anciens-numeros/ ou …/post.php?post=<ID>")
    return site, None, slug[0]


def has_issue(raw: str, number: int) -> bool:
    return re.search(rf'class="[^"]*\bbidul-{int(number)}\b', raw) is not None


def build_image_block(number: int, img_id: int, img_url: str, pdf_url: str) -> str:
    img_url, pdf_url = escape(img_url), escape(pdf_url)
    cls = f"bidul-{int(number)}"
    return (
        f'<!-- wp:image {{"id":{img_id},"sizeSlug":"large","linkDestination":"media","className":"{cls}"}} -->\n'
        f'<figure class="wp-block-image size-large {cls}"><a href="{img_url}"><img src="{img_url}" alt="" '
        f'class="wp-image-{img_id}"/></a><figcaption class="wp-element-caption"><a href="{pdf_url}" '
        f'target="_blank" rel="noreferrer noopener">&#x1f4c4; Lire le PDF</a></figcaption></figure>\n'
        '<!-- /wp:image -->')


def insert_issue(raw: str, number: int, img_id: int, img_url: str, pdf_url: str) -> str:
    """Ajoute le bloc image en fin de galerie et son id dans ``ids`` ; ne touche à rien d'autre."""
    end = raw.rfind(_GALLERY_END)
    close = raw.rfind("</figure>", 0, end) if end >= 0 else -1
    if close < 0:
        raise WordPressError("config", "Galerie introuvable dans la page (bloc wp:gallery attendu).")
    block = build_image_block(number, img_id, img_url, pdf_url)
    out = raw[:close] + "\n" + block + "\n" + raw[close:]
    return re.sub(r'(<!-- wp:gallery \{"ids":\[[0-9,]*)\]', rf"\g<1>,{img_id}]", out, count=1)


def _backup(raw: str, page_id: int) -> None:
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        path = BACKUP_DIR / f"page-{page_id}-{datetime.now():%Y%m%d-%H%M%S}.html"
        path.write_text(raw, encoding="utf-8")
        log.info("Sauvegarde de la page WordPress : %s", path)
    except OSError as e:
        log.warning("Sauvegarde de la page impossible : %s", e)


def add_issue(cfg: WordPressConfig, page_url: str, status: str, number: int, get_media) -> PublishResult | None:
    """Ajoute le numéro à la galerie. ``get_media()`` renvoie les médias téléversés (appelé seulement si besoin).

    Renvoie None si le numéro est déjà présent (rien n'est modifié ni téléversé).
    """
    if status not in ("draft", "publish"):
        raise WordPressError("config", f"Statut invalide : {status!r}")
    site, page_id, slug = parse_page_ref(page_url)
    site_cfg = replace(cfg, site_url=site)
    if page_id is None:
        found = _call(site_cfg, "GET", "pages", query=f"?slug={slug}&status=any&context=edit&_fields=id")
        if not found:
            raise WordPressError("not_found", f"Page « {slug} » introuvable sur {site}.")
        page_id = int(found[0]["id"])
    page = _call(site_cfg, "GET", f"pages/{page_id}", query="?context=edit&_fields=id,content")
    raw = (page.get("content") or {}).get("raw")
    if raw is None:
        raise WordPressError("forbidden", "Contenu brut de la page illisible : droits insuffisants.")
    if has_issue(raw, number):
        log.info("Le Bidul %s est déjà dans la page %s", number, page_id)
        return None
    media = get_media()
    content = insert_issue(raw, number, media.img_id, media.img_url, media.pdf_url)
    _backup(raw, page_id)
    res = _call(site_cfg, "POST", f"pages/{page_id}", body={"content": content, "status": status})
    return PublishResult(page_id=page_id, status=str(res.get("status", status)),
                         link=str(res.get("link", "")), modified=str(res.get("modified", "")))
