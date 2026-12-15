# leTruc/wordpress_panel.py
# -*- coding: utf-8 -*-
"""Section « Publication WordPress » : l'agenda HTML est publié par le bouton « Créer le Bidul »."""
import logging
import tkinter as tk
from tkinter import ttk

from publisher import wordpress as wp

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

    tk.Label(frame, justify="left", fg="gray40",
             text="Le contenu de la page est remplacé par l'agenda. « Brouillon » repasse en brouillon une page "
                  "déjà publiée.\nLes identifiants sont mémorisés en clair dans un fichier local ignoré par git."
             ).grid(row=5, column=0, columnspan=2, sticky="w", padx=5)

    ui_row['r'] += 1


def collect_wordpress_publish(app) -> dict:
    """Valide la saisie, mémorise les identifiants et renvoie les paramètres de publication.

    Lève ``WordPressError`` si la saisie est invalide.
    """
    site_url, page_id = wp.parse_page_url(app.wp_url_var.get())
    cfg = wp.WordPressConfig(site_url, app.wp_user_var.get().strip(), app.wp_password_var.get().strip(), page_id)
    cfg.validate()
    try:
        wp.save_config(cfg)
    except OSError as e:
        log.warning("Identifiants WordPress non mémorisés : %s", e)
    return {"cfg": cfg, "status": app.wp_status_var.get()}
