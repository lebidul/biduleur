"""Création du brouillon de l'article « Le Bidul du mois » sur WordPress.

Téléverse le PDF et la photo de couverture dans la médiathèque, puis crée (ou met à jour, tant
qu'il est en brouillon) l'article ``le-bidul-de-<mois>-<année>-<numéro>``. Toujours en brouillon.
"""
from __future__ import annotations

import io
import logging
import mimetypes
import uuid
from html import escape
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from publisher.wordpress import PublishResult, WordPressConfig, WordPressError, _call

log = logging.getLogger(__name__)

MOIS_TITRE = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
              "septembre", "octobre", "novembre", "décembre"]
MOIS_SLUG = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout",
             "septembre", "octobre", "novembre", "decembre"]
COVER_MAX_SIDE = 2000


def pdf_upload_name(year: int, month: int, number: int) -> str:
    return f"{year}-{month:02d} Bidul-{number}.pdf"


def article_title(year: int, month: int, number: int) -> str:
    return f"Le Bidul de {MOIS_TITRE[month - 1]} {year} #{number}"


def article_slug(year: int, month: int, number: int) -> str:
    return f"le-bidul-de-{MOIS_SLUG[month - 1]}-{year}-{number}"


def article_url(site_url: str, year: int, month: int, number: int) -> str:
    return f"{site_url.rstrip('/')}/{article_slug(year, month, number)}/"


def slug_from_url(url: str) -> str:
    """Slug d'un article à partir de son URL (ou d'un slug seul) ; vide si rien d'exploitable."""
    from urllib.parse import urlparse
    path = urlparse(url.strip()).path if "://" in url else url.strip()
    parts = [x for x in path.split("/") if x]
    return parts[-1] if parts else ""


def build_content(pdf_id: int, pdf_url: str, pdf_label: str, img_id: int, img_url: str) -> str:
    """Blocs Gutenberg : fichier PDF à télécharger puis photo de couverture centrée."""
    anchor = f"wp-block-file--media-{uuid.uuid4()}"
    pdf_url, img_url, pdf_label = escape(pdf_url), escape(img_url), escape(pdf_label)
    return (
        '<!-- wp:group {"layout":{"type":"constrained"}} -->\n<div class="wp-block-group">'
        f'<!-- wp:file {{"id":{pdf_id},"href":"{pdf_url}","displayPreview":false}} -->\n'
        f'<div class="wp-block-file"><a id="{anchor}" href="{pdf_url}">{pdf_label}</a>'
        f'<a href="{pdf_url}" class="wp-block-file__button wp-element-button" download '
        f'aria-describedby="{anchor}">Télécharger</a></div>\n<!-- /wp:file -->\n\n'
        f'<!-- wp:image {{"id":{img_id},"sizeSlug":"full","linkDestination":"media","align":"center"}} -->\n'
        f'<figure class="wp-block-image aligncenter size-full"><a href="{img_url}">'
        f'<img src="{img_url}" alt="" class="wp-image-{img_id}"/></a></figure>\n<!-- /wp:image --></div>\n'
        '<!-- /wp:group -->')


def _cover_jpeg(path: str) -> bytes:
    """Couverture en JPEG, côté max 2000 px (évite les fichiers trop lourds pour WordPress)."""
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((COVER_MAX_SIDE, COVER_MAX_SIDE))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88, optimize=True)
        return buf.getvalue()


@dataclass
class IssueMedia:
    pdf_id: int
    pdf_url: str
    img_id: int
    img_url: str


def _multipart(data: bytes, filename: str, mime: str) -> tuple[bytes, str]:
    """Corps ``multipart/form-data`` (champ « file »), comme un formulaire de navigateur."""
    boundary = "----LeTruc" + uuid.uuid4().hex
    safe = filename.replace('"', "").replace("\r", "").replace("\n", "")
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{safe}"; '
            f"filename*=UTF-8''{quote(filename)}\r\nContent-Type: {mime}\r\n\r\n").encode("utf-8")
    return head + data + f"\r\n--{boundary}--\r\n".encode("ascii"), f"multipart/form-data; boundary={boundary}"


def _upload(cfg: WordPressConfig, data: bytes, filename: str, mime: str) -> dict:
    body, content_type = _multipart(data, filename, mime)
    try:
        media = _call(cfg, "POST", "media", raw=body, headers={"Content-Type": content_type})
    except WordPressError as e:
        e.args = (f"{e.args[0] if e.args else e} [téléversement de « {filename} », {len(data) / 1e6:.1f} Mo, {mime}]",)
        raise
    if "id" not in media or "source_url" not in media:
        raise WordPressError("http", "Téléversement : réponse inattendue du site.")
    return media


def check_files(pdf_path: str, cover_path: str) -> None:
    for label, path in (("PDF", pdf_path), ("Photo de couverture", cover_path)):
        if not path or not Path(path).is_file():
            raise WordPressError("config", f"{label} introuvable : {path!r}")


def upload_issue_media(cfg: WordPressConfig, year: int, month: int, number: int,
                       pdf_path: str, cover_path: str) -> IssueMedia:
    """Téléverse le PDF (``2026-12 Bidul-319.pdf``) et la couverture (JPEG) dans la médiathèque."""
    check_files(pdf_path, cover_path)
    pdf_name = pdf_upload_name(year, month, number)
    pdf = _upload(cfg, Path(pdf_path).read_bytes(), pdf_name,
                  mimetypes.guess_type(pdf_name)[0] or "application/pdf")
    img = _upload(cfg, _cover_jpeg(cover_path), f"Le-Bidul-{number}.jpg", "image/jpeg")
    return IssueMedia(int(pdf["id"]), pdf["source_url"], int(img["id"]), img["source_url"])


def create_bidul_draft(cfg: WordPressConfig, year: int, month: int, number: int,
                       pdf_path: str, cover_path: str, media: IssueMedia | None = None,
                       slug: str | None = None) -> PublishResult:
    """Crée (ou met à jour s'il est encore en brouillon) l'article du Bidul du mois, en brouillon."""
    cfg.validate()
    if not 1 <= month <= 12 or number <= 0:
        raise WordPressError("config", "Mois ou numéro du Bidul invalide.")
    check_files(pdf_path, cover_path)

    slug = slug or article_slug(year, month, number)
    existing = _call(cfg, "GET", "posts", query=f"?slug={slug}&status=any&context=edit&_fields=id,status")
    if existing and existing[0].get("status") != "draft":
        raise WordPressError("config", f"L'article « {slug} » existe déjà et n'est plus en brouillon "
                                       f"(statut {existing[0].get('status')}) : il n'a pas été modifié.")

    media = media or upload_issue_media(cfg, year, month, number, pdf_path, cover_path)
    content = build_content(media.pdf_id, media.pdf_url, pdf_upload_name(year, month, number)[:-4],
                            media.img_id, media.img_url)

    body = {"title": article_title(year, month, number), "slug": slug, "status": "draft", "content": content}
    log.info("Création du brouillon WordPress : %s", slug)
    path = f"posts/{int(existing[0]['id'])}" if existing else "posts"
    post = _call(cfg, "POST", path, body=body)
    return PublishResult(page_id=int(post.get("id", 0)), status=str(post.get("status", "draft")),
                         link=str(post.get("link", "")), modified=str(post.get("modified", "")))
