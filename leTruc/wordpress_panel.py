# leTruc/wordpress_panel.py
# -*- coding: utf-8 -*-
"""Section « Publication WordPress » : envoie l'agenda HTML sur la page WordPress."""
import logging
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from publisher import wordpress as wp

log = logging.getLogger(__name__)

_STATUS_LABELS = {"Brouillon": "draft", "Publié": "publish"}


def create_wordpress_section(parent, app, ui_row):
    """Crée la section (identifiants lus dans publisher/wordpress_credentials.json, ignoré par git)."""
    cfg = wp.load_config()
    app.wp_site_var = tk.StringVar(value=cfg.site_url)
    app.wp_user_var = tk.StringVar(value=cfg.username)
    app.wp_password_var = tk.StringVar(value=cfg.app_password)
    app.wp_page_var = tk.StringVar(value=str(cfg.page_id) if cfg.page_id else "")
    app.wp_status_var = tk.StringVar(value="Brouillon")
    app.wp_markers_var = tk.BooleanVar(value=False)
    app.wp_queue = queue.Queue()

    frame = ttk.LabelFrame(parent, text="Publication WordPress (agenda HTML)", padding="10")
    frame.grid(row=ui_row['r'], column=0, columnspan=3, sticky="ew", pady=10)
    frame.columnconfigure(1, weight=1)

    rows = [("URL du site :", app.wp_site_var, ""), ("Identifiant :", app.wp_user_var, ""),
            ("Mot de passe d'application :", app.wp_password_var, "*"), ("ID de la page :", app.wp_page_var, "")]
    for i, (label, var, show) in enumerate(rows):
        tk.Label(frame, text=label).grid(row=i, column=0, sticky="e", padx=5, pady=3)
        tk.Entry(frame, textvariable=var, show=show).grid(row=i, column=1, sticky="ew", padx=5, pady=3)

    tk.Label(frame, text="Statut :").grid(row=4, column=0, sticky="e", padx=5, pady=3)
    ttk.Combobox(frame, textvariable=app.wp_status_var, values=list(_STATUS_LABELS), state="readonly",
                 width=12).grid(row=4, column=1, sticky="w", padx=5, pady=3)
    tk.Checkbutton(frame, text=f"Ne remplacer que le bloc entre {wp.MARKER_START} et {wp.MARKER_END}",
                   variable=app.wp_markers_var).grid(row=5, column=0, columnspan=3, sticky="w", padx=5, pady=3)
    tk.Label(frame, justify="left", fg="gray40",
             text="« Brouillon » repasse en brouillon une page déjà publiée. Le mot de passe est enregistré "
                  "en clair dans un fichier local ignoré par git.").grid(
        row=6, column=0, columnspan=3, sticky="w", padx=5)

    buttons = ttk.Frame(frame)
    buttons.grid(row=7, column=0, columnspan=3, sticky="e", pady=(8, 0))
    ttk.Button(buttons, text="Enregistrer les identifiants",
               command=lambda: _on_save(app)).pack(side=tk.LEFT, padx=5)
    app.wp_publish_button = ttk.Button(buttons, text="Publier sur WordPress",
                                       command=lambda: _on_publish(app))
    app.wp_publish_button.pack(side=tk.LEFT, padx=5)

    ui_row['r'] += 1


def _read_config(app) -> wp.WordPressConfig:
    page = app.wp_page_var.get().strip()
    if not page.isdigit():
        raise wp.WordPressError("config", "L'ID de la page doit être un nombre.")
    return wp.WordPressConfig(app.wp_site_var.get().strip(), app.wp_user_var.get().strip(),
                              app.wp_password_var.get().strip(), int(page))


def _on_save(app):
    try:
        wp.save_config(_read_config(app))
        messagebox.showinfo("WordPress", f"Identifiants enregistrés dans :\n{wp.CREDENTIALS_PATH}")
    except (wp.WordPressError, OSError) as e:
        messagebox.showerror("WordPress", str(e))


def _on_publish(app):
    input_file = app.input_var.get().strip()
    if not input_file:
        messagebox.showerror("WordPress", "Veuillez sélectionner un fichier d'entrée.")
        return
    try:
        cfg = _read_config(app)
        cfg.validate()
    except wp.WordPressError as e:
        messagebox.showerror("WordPress", str(e))
        return
    status = _STATUS_LABELS[app.wp_status_var.get()]
    markers = app.wp_markers_var.get()
    input2 = app.input2_var.get().strip() if app.summer_mode_var.get() else None
    action = "PUBLIER (visible par tous)" if status == "publish" else "enregistrer en BROUILLON"
    if not messagebox.askyesno(
            "WordPress", f"Envoyer l'agenda sur la page {cfg.page_id} de {cfg.site_url}\net {action} ?\n\n"
                         "Le contenu de la page sera "
                         + ("modifié entre les marqueurs." if markers else "remplacé par l'agenda.")):
        return

    app.wp_publish_button.config(state=tk.DISABLED)
    app.status_var.set("Publication WordPress en cours…")
    threading.Thread(target=_worker, args=(app, cfg, status, markers, input_file, input2), daemon=True).start()
    app.after(200, lambda: _poll(app, cfg))


def _worker(app, cfg, status, markers, input_file, input2):
    try:
        from biduleur.agenda_table import render_agenda_table
        fragment, _stats = render_agenda_table(input_file, input2)
        app.wp_queue.put(("ok", wp.publish_agenda(fragment, cfg, status=status, use_markers=markers)))
    except (wp.WordPressError, ValueError) as e:
        app.wp_queue.put(("error", e))
    except Exception as e:  # noqa: BLE001 - ne jamais laisser le thread mourir en silence
        log.exception("Publication WordPress : erreur inattendue")
        app.wp_queue.put(("error", e))


def _poll(app, cfg):
    try:
        kind, payload = app.wp_queue.get_nowait()
    except queue.Empty:
        app.after(200, lambda: _poll(app, cfg))
        return
    app.wp_publish_button.config(state=tk.NORMAL)
    if kind == "ok":
        app.status_var.set("Agenda publié sur WordPress.")
        messagebox.showinfo("WordPress", f"Agenda envoyé (statut : {payload.status}).\n{payload.link}")
    else:
        app.status_var.set("Échec de la publication WordPress.")
        messagebox.showerror("WordPress", wp.redact(str(payload), cfg))
