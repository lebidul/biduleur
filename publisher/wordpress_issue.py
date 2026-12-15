"""Publication d'un numéro du Bidul : article en brouillon et/ou ajout à la page « anciens numéros »."""
from __future__ import annotations

import logging

from publisher import wordpress as wp
from publisher.wordpress_anciens import add_issue
from publisher.wordpress_article import IssueMedia, create_bidul_draft, upload_issue_media

log = logging.getLogger(__name__)


def publish_issue(cfg: wp.WordPressConfig, year: int, month: int, number: int, pdf_path: str, cover_path: str,
                  article: bool, anciens: dict | None, slug: str | None = None) -> list[str]:
    """Exécute les étapes demandées (médias téléversés une seule fois) ; renvoie des lignes de résumé.

    anciens : {'url': str, 'status': 'publish'|'draft'} ou None. Une étape en échec n'arrête pas l'autre.
    """
    cache: list[IssueMedia] = []

    def get_media() -> IssueMedia:
        if not cache:
            cache.append(upload_issue_media(cfg, year, month, number, pdf_path, cover_path))
        return cache[0]

    lines: list[str] = []
    if article:
        try:
            res = create_bidul_draft(cfg, year, month, number, pdf_path, cover_path, media=get_media() if anciens else None,
                                     slug=slug)
            lines.append(f"  - WordPress, article en brouillon : {res.link}")
        except wp.WordPressError as e:
            log.error("Brouillon d'article WordPress échoué : %s", e)
            lines.append(f"  - ⚠ Article WordPress NON créé : {wp.redact(str(e), cfg)}")
    if anciens:
        try:
            res = add_issue(cfg, anciens["url"], anciens["status"], number, get_media)
            lines.append("  - WordPress, anciens numéros : Bidul %d déjà présent, page inchangée" % number
                         if res is None else f"  - WordPress, anciens numéros ({res.status}) : {res.link}")
        except wp.WordPressError as e:
            log.error("Mise à jour des anciens numéros échouée : %s", e)
            lines.append(f"  - ⚠ Page des anciens numéros NON mise à jour : {wp.redact(str(e), cfg)}")
    return lines
