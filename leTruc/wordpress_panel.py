# leTruc/wordpress_panel.py
# -*- coding: utf-8 -*-
"""Section « Publication WordPress » : l'agenda HTML est publié par le bouton « Créer le Bidul »."""
import logging
import os
import tkinter as tk
from tkinter import ttk

from publisher import wordpress as wp
from publisher.wordpress_anciens import DEFAULT_ANCIENS_URL, parse_page_ref

log = logging.getLogger(__name__)


def create_wordpress_section(parent, app, ui_row):
    """Crée la section (identifiants lus dans publisher/wordpress_credentials.json, ignoré par git)."""
    cfg = wp.load_config()
    page_id = cfg.page_id or wp.DEFAULT_PAGE_ID
    app.wp_publish_var = tk.BooleanVar(value=False)
    app.wp_url_var = tk.StringVar(value=wp.page_edit_url(cfg.site_url, page_id))
    app.wp_user_var = tk.StringVar(value=cfg.username)
    app.wp_password_var = tk.StringVar(value=cfg.app_password)
    app.wp_status_var = tk.StringVar(value="publish")
    app.wp_article_var = tk.BooleanVar(value=False)
    app.wp_number_var = tk.StringVar(value="")
    app.wp_article_url_var = tk.StringVar(value="")
    app.wp_anciens_var = tk.BooleanVar(value=False)
    app.wp_anciens_url_var = tk.StringVar(value=DEFAULT_ANCIENS_URL)
    app.wp_anciens_status_var = tk.StringVar(value="publish")

    frame = ttk.LabelFrame(parent, text="Publication WordPress (agenda HTML)", padding="10")
    frame.grid(row=ui_row['r'], column=0, columnspan=3, sticky="ew", pady=10)
    frame.columnconfigure(1, weight=1)

    tk.Checkbutton(frame, text="Publier l'agenda sur WordPress (avec « Créer le Bidul »)",
                   variable=app.wp_publish_var).grid(row=0, column=0, columnspan=2, sticky="w", padx=5, pady=3)

    rows = [("URL de la page :", app.wp_url_var, ""), ("Identifiant :", app.wp_user_var, ""),
            ("Mot de passe d'application :", app.wp_password_var, "*")]
    for i, (label, var, show) in enumerate(rows, start=1):
        tk.Label(frame, text=label).grid(row=i, column=0, sticky="e", padx=5, pady=3)
        tk.Entry(frame, textvariable=var, show=show).grid(row=i, column=1, sticky="ew", padx=5, pady=3)

    tk.Label(frame, text="Statut :").grid(row=4, column=0, sticky="e", padx=5, pady=3)
    radios = ttk.Frame(frame)
    radios.grid(row=4, column=1, sticky="w", padx=5, pady=3)
    tk.Radiobutton(radios, text="Publié", variable=app.wp_status_var, value="publish").pack(side=tk.LEFT)
    tk.Radiobutton(radios, text="Brouillon", variable=app.wp_status_var, value="draft").pack(
        side=tk.LEFT, padx=(15, 0))

    tk.Label(frame, justify="left", fg="gray40", wraplength=720, text="Le contenu de la page est remplacé par l'agenda. « Brouillon » repasse en brouillon une page déjà publiée.").grid(
        row=5, column=0, columnspan=2, sticky="w", padx=5)

    article = ttk.Frame(frame)
    article.grid(row=6, column=0, columnspan=2, sticky="ew", padx=5, pady=(8, 3))
    tk.Checkbutton(article, text="Création du brouillon de l'article du Bidul du mois (PDF + couverture)",
                   variable=app.wp_article_var).pack(side=tk.LEFT)
    tk.Label(article, text="  N° du Bidul :").pack(side=tk.LEFT)
    tk.Entry(article, textvariable=app.wp_number_var, width=6).pack(side=tk.LEFT)
    tk.Label(article, text="  URL de l'article :").pack(side=tk.LEFT)
    tk.Entry(article, textvariable=app.wp_article_url_var).pack(side=tk.LEFT, fill=tk.X, expand=True)

    _autofill_article_url(app, cfg.site_url)

    tk.Label(frame, justify="left", fg="gray40", wraplength=720, text="Crée l'article en brouillon (jamais publié automatiquement) avec le PDF et la photo de couverture (section Couverture). L'URL est pré-remplie selon la convention ; modifiable, par exemple pour un test.").grid(
        row=7, column=0, columnspan=2, sticky="w", padx=5)

    anciens = ttk.Frame(frame)
    anciens.grid(row=8, column=0, columnspan=2, sticky="ew", padx=5, pady=(8, 3))
    anciens.columnconfigure(1, weight=1)
    tk.Checkbutton(anciens, text="Mettre à jour la page des anciens numéros (ajoute la couverture + le PDF) :",
                   variable=app.wp_anciens_var).grid(row=0, column=0, columnspan=2, sticky="w")
    tk.Label(anciens, text="URL de la page :").grid(row=1, column=0, sticky="e", pady=3)
    tk.Entry(anciens, textvariable=app.wp_anciens_url_var).grid(row=1, column=1, sticky="ew", padx=5, pady=3)
    tk.Label(anciens, text="Statut :").grid(row=2, column=0, sticky="e")
    ar = ttk.Frame(anciens)
    ar.grid(row=2, column=1, sticky="w", padx=5)
    tk.Radiobutton(ar, text="Publié", variable=app.wp_anciens_status_var, value="publish").pack(side=tk.LEFT)
    tk.Radiobutton(ar, text="Brouillon", variable=app.wp_anciens_status_var, value="draft").pack(
        side=tk.LEFT, padx=(15, 0))

    tk.Label(frame, justify="left", fg="gray40", wraplength=720, text="Ajoute la couverture (section Couverture) et le lien « Lire le PDF » à la fin de la galerie, sans toucher au reste de la page ;\nsans effet si ce numéro y figure déjà. Le statut choisi s'applique à toute la page.").grid(
        row=9, column=0, columnspan=2, sticky="w", padx=5)
    tk.Label(frame, justify="left", fg="gray40", wraplength=720, text="Identifiant et mot de passe d'application : mémorisés en clair dans un fichier local ignoré par git, jamais exportés avec la config.").grid(
        row=10, column=0, columnspan=2, sticky="w", padx=5)

    ui_row['r'] += 1


def _autofill_article_url(app, site_url):
    """Pré-remplit l'URL de l'article selon la convention (mois/année du fichier d'entrée + N°).

    Une URL saisie à la main n'est jamais écrasée ; seule une valeur auto-générée est remise à jour.
    """
    from biduleur.agenda_table import _year_month
    from publisher.wordpress_article import article_url
    last = {"auto": ""}

    def refresh(*_):
        number = app.wp_number_var.get().strip()
        cur = app.wp_article_url_var.get().strip()
        if cur and cur != last["auto"]:
            return
        auto = ""
        if number.isdigit() and int(number) > 0:
            try:
                year, month = _year_month(app.input_var.get().strip())
                auto = article_url(site_url or wp.DEFAULT_SITE_URL, year, month, int(number))
            except Exception:  # fichier absent / mois illisible : on laisse vide
                auto = ""
        last["auto"] = auto
        app.wp_article_url_var.set(auto)

    app._wp_auto_url = last
    app._wp_refresh_url = refresh
    app.wp_number_var.trace_add("write", refresh)
    app.input_var.trace_add("write", refresh)


def collect_wordpress(app) -> tuple[dict | None, dict | None]:
    """Valide la saisie, mémorise les identifiants ; renvoie (agenda, numéro), None si non coché.

    Lève une exception avec un message lisible si la saisie est invalide.
    """
    if hasattr(app, "_wp_refresh_url"):
        app._wp_refresh_url()  # l'URL de l'article est toujours affichée avant l'exécution
    site_url, page_id = wp.parse_page_url(app.wp_url_var.get())
    cfg = wp.WordPressConfig(site_url, app.wp_user_var.get().strip(), app.wp_password_var.get().strip(), page_id)
    cfg.validate()
    issue = None
    if app.wp_article_var.get() or app.wp_anciens_var.get():
        number = app.wp_number_var.get().strip()
        if not number.isdigit() or int(number) <= 0:
            raise ValueError("Le numéro du Bidul doit être un nombre (ex. 319).")
        cover = app.cover_var.get().strip()
        if not cover or not os.path.isfile(cover):
            raise ValueError("L'article / les anciens numéros nécessitent la photo de couverture (section Couverture).")
        anciens = None
        if app.wp_anciens_var.get():
            parse_page_ref(app.wp_anciens_url_var.get())  # valide l'URL
            anciens = {"url": app.wp_anciens_url_var.get().strip(), "status": app.wp_anciens_status_var.get()}
        slug = None
        if app.wp_article_var.get():
            from publisher.wordpress_article import slug_from_url
            slug = slug_from_url(app.wp_article_url_var.get()) or None
        issue = {"cfg": cfg, "number": int(number), "article": app.wp_article_var.get(), "anciens": anciens,
                 "slug": slug}
    try:
        wp.save_config(cfg)
    except OSError as e:
        log.warning("Identifiants WordPress non mémorisés : %s", e)
    agenda = {"cfg": cfg, "status": app.wp_status_var.get()} if app.wp_publish_var.get() else None
    return agenda, issue


# ------------------------------------------------- import / export de la config
def wordpress_to_dict(app) -> dict:
    """Options WordPress pour l'export de config (sans identifiant ni mot de passe : fichier local dédié)."""
    auto = getattr(app, "_wp_auto_url", {}).get("auto", "")
    url = app.wp_article_url_var.get().strip()
    return {
        "publish": app.wp_publish_var.get(),
        "page_url": app.wp_url_var.get().strip(),
        "status": app.wp_status_var.get(),
        "article": app.wp_article_var.get(),
        "number": app.wp_number_var.get().strip(),
        "article_url": "" if url == auto else url,  # vide = convention
        "anciens": app.wp_anciens_var.get(),
        "anciens_url": app.wp_anciens_url_var.get().strip(),
        "anciens_status": app.wp_anciens_status_var.get(),
    }


def apply_wordpress_dict(app, d: dict | None) -> None:
    """Applique les options WordPress d'une config importée (clés absentes : valeur actuelle conservée)."""
    if not isinstance(d, dict) or not hasattr(app, "wp_publish_var"):
        return

    def _set(var, key, cast=lambda v: v):
        if key in d and d[key] is not None:
            var.set(cast(d[key]))

    _set(app.wp_publish_var, "publish", bool)
    _set(app.wp_url_var, "page_url")
    _set(app.wp_status_var, "status")
    _set(app.wp_article_var, "article", bool)
    app.wp_article_url_var.set("")  # repart de la convention, puis surcharge éventuelle
    _set(app.wp_number_var, "number", str)
    if d.get("article_url"):
        app.wp_article_url_var.set(str(d["article_url"]))
    _set(app.wp_anciens_var, "anciens", bool)
    _set(app.wp_anciens_url_var, "anciens_url")
    _set(app.wp_anciens_status_var, "anciens_status")
    if hasattr(app, "_wp_refresh_url"):
        app._wp_refresh_url()
