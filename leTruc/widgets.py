# leTruc/widgets.py
# -*- coding: utf-8 -*-
# v1.4.2 : Ajout section abréviations
import tkinter as tk
from tkinter import ttk

from tkinterdnd2 import DND_FILES
from .callbacks import on_drop_input_file, on_drop_cover_file, _on_font_selected
from .tooltips import Tooltip
from .wordpress_panel import create_wordpress_section

_FONT_OPTIONS_CACHE = None

def _get_font_options():
    """Retourne la liste des polices disponibles (avec cache)."""
    global _FONT_OPTIONS_CACHE
    if _FONT_OPTIONS_CACHE is not None:
        return _FONT_OPTIONS_CACHE
    try:
        from misenpageur.misenpageur.font_discovery import get_available_font_names
        _FONT_OPTIONS_CACHE = get_available_font_names()
    except Exception:
        _FONT_OPTIONS_CACHE = [
            "Arial", "Arial Narrow", "Courier New",
            "Helvetica", "Times New Roman",
        ]
    return _FONT_OPTIONS_CACHE


def _create_font_preview_label(parent) -> tk.Label:
    """Crée un label de prévisualisation pour un sélecteur de police."""
    return tk.Label(parent, text="", anchor="w", width=25, relief="groove", padx=5)


# Ce fichier a une responsabilité unique : créer et placer tous les widgets de l'interface. Il ne contiendra aucune logique d'action (pas de command=... qui font des choses compliquées).
# La stratégie est de créer une fonction principale create_all qui appelle des sous-fonctions pour chaque grande section de l'interface (une pour la section "Fichier d'entrée", une pour la section "Logos", etc.). C'est beaucoup plus propre et lisible.
# # Notez que pour les widgets qui auront besoin d'une action (comme les boutons), nous les stockons dans l'instance de l'application (ex: app.input_button = ...). Le fichier callbacks.py les récupérera plus tard pour leur assigner une commande.
# widgets.py est "stupide". Il ne fait que créer les briques de l'interface (tk.Label, tk.Entry) et les stocker dans app. Il ne sait pas quand les afficher ou les cacher.
# callbacks.py est "intelligent".
# assign_all_callbacks agit comme un électricien : il connecte les interrupteurs aux lampes. Ici, il connecte la variable app.logos_layout_var à la fonction on_toggle_padding_widget en utilisant .trace_add("write", ...). Cela signifie : "À chaque fois que la valeur de cette variable change, exécute cette fonction".
# on_toggle_padding_widget contient la logique if/else pour décider s'il faut afficher ou cacher les widgets en utilisant .grid() et .grid_remove().
# L'appel on_toggle_padding_widget(app) à la fin de assign_all_callbacks est crucial pour s'assurer que l'interface est dans le bon état dès le démarrage.

def create_all(app):
    """
    Fonction principale qui orchestre la création de toutes les sections de widgets.

    Args:
        app: L'instance principale de la classe Application.
    """
    # 'main_frame' est le cadre scrollable créé dans app.py
    main_frame = app.scrollable_frame
    main_frame.columnconfigure(1, weight=1)

    # On utilise un dictionnaire pour passer le compteur de ligne
    # C'est une astuce pour le passer par référence
    ui_row = {'r': 0}

    _create_input_section(main_frame, app, ui_row)
    _create_ours_section(main_frame, app, ui_row)
    _create_logos_section(main_frame, app, ui_row)
    _create_cucaracha_section(main_frame, app, ui_row)
    _create_cover_section(main_frame, app, ui_row)
    _create_page_layout_section(main_frame, app, ui_row)
    _create_inline_images_section(main_frame, app, ui_row)
    _create_teriaki_experimental_section(main_frame, app, ui_row)
    _create_abbreviations_section(main_frame, app, ui_row)  # ✨ NOUVEAU v1.4.2
    _create_date_sep_section(main_frame, app, ui_row)
    _create_poster_section(main_frame, app, ui_row)
    _create_stories_section(main_frame, app, ui_row)
    _create_output_section(main_frame, app, ui_row)
    create_wordpress_section(main_frame, app, ui_row)


def _create_input_section(parent, app, ui_row):
    """Crée la section pour le fichier d'entrée et les modèles."""
    r = ui_row['r']

    # 1. On crée un cadre principal qui servira de zone de dépôt.
    drop_zone = ttk.Frame(parent, relief="sunken", borderwidth=2, padding=20)
    drop_zone.grid(row=r, column=0, columnspan=3, sticky="ew", padx=10, pady=10)

    # On configure les colonnes et lignes internes pour centrer le contenu.
    drop_zone.columnconfigure(0, weight=1)
    drop_zone.rowconfigure(0, weight=1)
    drop_zone.rowconfigure(2, weight=1)

    # 2. On crée le label qui affichera le message ou le nom du fichier.
    app.drop_zone_label = ttk.Label(
        drop_zone,
        text="Glissez-déposez votre fichier (XLS/CSV) ici",
        font=("Arial", 12),
        anchor="center"
    )
    app.drop_zone_label.grid(row=0, column=0, pady=(0, 10))

    # 3. Un petit label "ou" pour séparer.
    ttk.Label(drop_zone, text="— ou —").grid(row=1, column=0)

    # 4. On place le bouton "Parcourir" à l'intérieur de la zone.
    # Le bouton hérite déjà de sa commande depuis `callbacks.assign_all`.
    app.input_button = tk.Button(drop_zone, text="Sélectionner un fichier...")
    app.input_button.grid(row=2, column=0, pady=(10, 0))

    # 5. On applique les bindings de glisser-déposer au cadre ET au label principal.
    # C'est important pour que le dépôt fonctionne même si on vise le texte.
    drop_zone.drop_target_register(DND_FILES)
    app.drop_zone_label.drop_target_register(DND_FILES)

    drop_zone.dnd_bind('<<Drop>>', lambda event: on_drop_input_file(app, event))
    app.drop_zone_label.dnd_bind('<<Drop>>', lambda event: on_drop_input_file(app, event))
    r += 1

    # --- Mode Bidul d'été (juillet + août) ---
    app.summer_mode_check = tk.Checkbutton(
        parent,
        text="🌞 Mode Bidul d'été (fusion de 2 fichiers, séparateurs JUILLET/AOÛT, section FESTIVALS)",
        variable=app.summer_mode_var,
    )
    app.summer_mode_check.grid(row=r, column=0, columnspan=3, sticky="w", padx=10, pady=(5, 0))
    Tooltip(app.summer_mode_check,
            text="Active le mode 'Bidul d'été' :\n"
                 " • Permet d'ajouter un 2ᵉ fichier d'entrée (août typiquement)\n"
                 " • Insère un séparateur centré au changement de mois (JUILLET / AOÛT)\n"
                 " • Toute ligne avec DATE = 'Festivals' est routée vers la section\n"
                 "   FESTIVALS en début d'agenda (idem 'Coups de coeur et en bref').")
    r += 1

    # 2ᵉ zone de drop (visible uniquement en mode été)
    app.drop_zone_2 = ttk.Frame(parent, relief="sunken", borderwidth=2, padding=15)
    app.drop_zone_2.columnconfigure(0, weight=1)
    app.drop_zone_2_label = ttk.Label(
        app.drop_zone_2,
        text="📅 Glissez-déposez le 2ᵉ fichier (mois suivant) ici — optionnel",
        font=("Arial", 10),
        anchor="center",
    )
    app.drop_zone_2_label.grid(row=0, column=0, pady=(0, 5))
    app.input2_button = tk.Button(app.drop_zone_2, text="Sélectionner un 2ᵉ fichier…")
    app.input2_button.grid(row=1, column=0)

    app.drop_zone_2.drop_target_register(DND_FILES)
    app.drop_zone_2_label.drop_target_register(DND_FILES)
    # Le binding sera défini dans callbacks.py (on_drop_input_file_2)
    app.drop_zone_2_row = r  # stocker la ligne pour le toggle
    # Pas de .grid() ici : la visibilité est gérée par le callback on_toggle_summer_mode
    r += 1

    # --- Choix du style de séparation entre les 2 mois ---
    app.summer_sep_frame = ttk.Frame(parent)
    ttk.Label(app.summer_sep_frame, text="Style de séparation entre les 2 mois :").grid(
        row=0, column=0, sticky="w", padx=(10, 5)
    )
    app.summer_sep_banner_rb = ttk.Radiobutton(
        app.summer_sep_frame,
        text="Bandeau de mois (gros AVRIL / MAI)",
        variable=app.summer_separator_style_var,
        value="banner",
    )
    app.summer_sep_banner_rb.grid(row=0, column=1, sticky="w", padx=5)
    app.summer_sep_inline_rb = ttk.Radiobutton(
        app.summer_sep_frame,
        text="Mois inline (Dimanche 12 Avril)",
        variable=app.summer_separator_style_var,
        value="inline",
    )
    app.summer_sep_inline_rb.grid(row=0, column=2, sticky="w", padx=5)
    app.summer_sep_frame_row = r  # mémorise la ligne pour le toggle de visibilité
    r += 1

    models_frame = ttk.Frame(parent)
    models_frame.grid(row=r, column=1, columnspan=2, sticky="w", padx=5, pady=(0, 10))
    tk.Label(models_frame, text="Télécharger un modèle :").pack(side=tk.LEFT, anchor=tk.W)
    app.csv_template_button = tk.Button(models_frame, text="Modèle CSV")
    app.csv_template_button.pack(side=tk.LEFT, padx=5)
    app.xlsx_template_button = tk.Button(models_frame, text="Modèle XLSX")
    app.xlsx_template_button.pack(side=tk.LEFT, padx=5)
    r += 1

    ttk.Separator(parent, orient='horizontal').grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    r += 1
    ui_row['r'] = r


def _create_ours_section(parent, app, ui_row):
    """Crée la section pour l'image de fond de l'ours."""
    r = ui_row['r']

    # On utilise un LabelFrame pour un meilleur regroupement visuel
    app.ours_frame = ttk.LabelFrame(parent, text="Ours", padding="10")
    app.ours_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    app.ours_frame.columnconfigure(1, weight=1)

    # Ligne 0 : Radio buttons pour le type de source
    tk.Label(app.ours_frame, text="Source :").grid(row=0, column=0, sticky="e", padx=5, pady=5)
    ours_layout_radios = ttk.Frame(app.ours_frame)
    ours_layout_radios.grid(row=0, column=1, columnspan=2, sticky="w")
    tk.Radiobutton(ours_layout_radios, text="Fichier SVG", variable=app.ours_layout_var, value="svg").pack(
        side=tk.LEFT, padx=5)
    tk.Radiobutton(ours_layout_radios, text="Image PNG", variable=app.ours_layout_var, value="png").pack(
        side=tk.LEFT, padx=5)

    # Ligne 1 : Widgets SVG (affichés par défaut)
    app.ours_svg_label = tk.Label(app.ours_frame, text="Fichier SVG :")
    app.ours_svg_entry = tk.Entry(app.ours_frame, textvariable=app.ours_svg_var)
    app.ours_svg_button = tk.Button(app.ours_frame, text="Parcourir…")

    # Ligne 1 : Widgets PNG (cachés par défaut)
    app.ours_png_label = tk.Label(app.ours_frame, text="Image de fond (PNG) :")
    app.ours_png_entry = tk.Entry(app.ours_frame, textvariable=app.ours_png_var)
    app.ours_png_button = tk.Button(app.ours_frame, text="Parcourir…")

    # Ligne 2 : Widget pour l'aperçu (PNG uniquement)
    app.ours_preview = tk.Label(app.ours_frame, text="Aucun aperçu", relief="sunken", padx=5, pady=5)

    # Stocker la ligne pour le callback
    app.ours_widgets_row = 1

    r += 1
    ui_row['r'] = r


def _create_logos_section(parent, app, ui_row):
    """Crée la section pour les paramètres des logos."""
    r = ui_row['r']
    app.logos_frame = ttk.LabelFrame(parent, text="Paramètres des Logos", padding="10")
    app.logos_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    app.logos_frame.columnconfigure(1, weight=1)

    lr = 0
    # Widgets du dossier logos (affichés seulement pour colonnes/optimise)
    app.logos_dir_label = tk.Label(app.logos_frame, text="Dossier logos :")
    app.logos_dir_label.grid(row=lr, column=0, sticky="e", padx=5, pady=5)
    app.logos_dir_entry = tk.Entry(app.logos_frame, textvariable=app.logos_var)
    app.logos_dir_entry.grid(row=lr, column=1, sticky="ew", padx=5, pady=5)
    app.logos_button = tk.Button(app.logos_frame, text="Parcourir…")
    app.logos_button.grid(row=lr, column=2, padx=5, pady=5)
    lr += 1

    tk.Label(app.logos_frame, text="Répartition :").grid(row=lr, column=0, sticky="e", padx=5, pady=5)
    logos_layout_radios = ttk.Frame(app.logos_frame)
    logos_layout_radios.grid(row=lr, column=1, columnspan=2, sticky="w")

    app.logos_padding_label = tk.Label(app.logos_frame, text="Marge (mm) :")
    app.logos_padding_entry = tk.Entry(app.logos_frame, textvariable=app.logos_padding_var, width=10)

    # La commande sera ajoutée dans callbacks.py en utilisant .trace_add sur la variable
    tk.Radiobutton(logos_layout_radios, text="2 Colonnes", variable=app.logos_layout_var, value="colonnes").pack(
        side=tk.LEFT, padx=5)
    tk.Radiobutton(logos_layout_radios, text="Optimisée", variable=app.logos_layout_var, value="optimise").pack(
        side=tk.LEFT, padx=5)
    tk.Radiobutton(logos_layout_radios, text="Fichier SVG", variable=app.logos_layout_var, value="svg").pack(
        side=tk.LEFT, padx=5)
    lr += 1

    # Widgets du fichier SVG (affichés seulement pour svg)
    app.logos_svg_label = tk.Label(app.logos_frame, text="Fichier SVG :")
    app.logos_svg_entry = tk.Entry(app.logos_frame, textvariable=app.logos_svg_var)
    app.logos_svg_button = tk.Button(app.logos_frame, text="Parcourir…")

    # On stocke la ligne pour le callback
    app.logos_padding_row = lr
    app.logos_svg_row = lr
    lr += 1

    # Widgets du fichier SVG impression (debug-only, même visibilité que la section logos)
    app.logos_print_svg_label = tk.Label(app.logos_frame, text="SVG Impression :")
    app.logos_print_svg_entry = tk.Entry(app.logos_frame, textvariable=app.logos_print_svg_var)
    app.logos_print_svg_button = tk.Button(app.logos_frame, text="Parcourir…")
    app.logos_print_svg_row = lr

    r += 1
    ui_row['r'] = r


def _create_cucaracha_section(parent, app, ui_row):
    """Crée la section pour la boîte Cucaracha."""
    r = ui_row['r']
    app.cucaracha_frame = ttk.LabelFrame(parent, text="Boîte 'Cucaracha'", padding="10")
    app.cucaracha_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    app.cucaracha_frame.columnconfigure(1, weight=1)

    # --- Widgets communs (Boutons Radio) ---
    radio_frame = ttk.Frame(app.cucaracha_frame)
    radio_frame.grid(row=0, column=0, columnspan=3, sticky="w")

    radio_none = tk.Radiobutton(radio_frame, text="Rien", variable=app.cucaracha_type_var, value="none")
    radio_none.pack(side=tk.LEFT)

    radio_text = tk.Radiobutton(radio_frame, text="Texte", variable=app.cucaracha_type_var, value="text")
    radio_text.pack(side=tk.LEFT)

    radio_image = tk.Radiobutton(radio_frame, text="Image", variable=app.cucaracha_type_var, value="image")
    radio_image.pack(side=tk.LEFT)

    Tooltip(radio_none, text="Aucun contenu ne sera affiché dans la boîte Cucaracha.")
    Tooltip(radio_text,
            text="Affiche un bloc de texte personnalisé dans la boîte.\n\nIdéal pour des annonces ou des informations supplémentaires.")
    Tooltip(radio_image,
            text="Affiche une image personnalisée dans la boîte.\n\nL'image sera redimensionnée pour s'adapter à la hauteur de la boîte.")

    # --- Widgets pour le type "Texte" ---
    app.cucaracha_text_widget = tk.Text(app.cucaracha_frame, height=4, wrap=tk.WORD)
    app.cucaracha_text_widget.insert("1.0", app.cucaracha_value_var.get())
    Tooltip(app.cucaracha_text_widget, text="Entrez ici le texte à afficher. Les sauts de ligne sont pris en compte.")

    # Cadre pour les options de police
    app.cucaracha_font_frame = ttk.Frame(app.cucaracha_frame)

    # Widgets de police
    app.cucaracha_font_label = tk.Label(app.cucaracha_font_frame, text="Police :")
    app.cucaracha_font_combo = ttk.Combobox(app.cucaracha_font_frame, textvariable=app.cucaracha_font_var,
                                            values=_get_font_options(), width=30)
    app.cucaracha_font_size_label = tk.Label(app.cucaracha_font_frame, text="Taille (pt):")
    app.cucaracha_font_size_entry = tk.Entry(app.cucaracha_font_frame, textvariable=app.cucaracha_font_size_var,
                                             width=5)

    Tooltip(app.cucaracha_font_combo, text="Choisissez la famille de police pour le texte de la boîte.")
    Tooltip(app.cucaracha_font_size_entry, text="Taille de la police en points (pt). Les décimales sont acceptées (ex : 7.3).")

    # Organisation des widgets de police
    app.cucaracha_font_label.pack(side=tk.LEFT)
    app.cucaracha_font_combo.pack(side=tk.LEFT, padx=(0, 10))
    app.cucaracha_font_preview = _create_font_preview_label(app.cucaracha_font_frame)
    app.cucaracha_font_preview.pack(side=tk.LEFT, padx=(0, 10))
    app.cucaracha_font_combo.bind("<<ComboboxSelected>>",
                                  lambda e: _on_font_selected(app, app.cucaracha_font_var, app.cucaracha_font_preview))
    _on_font_selected(app, app.cucaracha_font_var, app.cucaracha_font_preview)
    app.cucaracha_font_size_label.pack(side=tk.LEFT)
    app.cucaracha_font_size_entry.pack(side=tk.LEFT)

    # --- Taille dynamique (auto-shrink si le texte ne rentre pas) ---
    app.cucaracha_dyn_frame = ttk.Frame(app.cucaracha_frame)
    tk.Label(app.cucaracha_dyn_frame, text="Mode taille :").pack(side=tk.LEFT)
    rb_fixed = tk.Radiobutton(
        app.cucaracha_dyn_frame, text="Fixe",
        variable=app.cucaracha_font_size_mode_var, value="fixed"
    )
    rb_fixed.pack(side=tk.LEFT)
    rb_auto = tk.Radiobutton(
        app.cucaracha_dyn_frame, text="Auto (réduit pour tenir)",
        variable=app.cucaracha_font_size_mode_var, value="auto"
    )
    rb_auto.pack(side=tk.LEFT, padx=(0, 10))
    tk.Label(app.cucaracha_dyn_frame, text="Min (pt) :").pack(side=tk.LEFT)
    tk.Entry(app.cucaracha_dyn_frame, textvariable=app.cucaracha_font_size_min_var, width=4).pack(side=tk.LEFT)
    tk.Label(app.cucaracha_dyn_frame, text="Max (pt) :").pack(side=tk.LEFT, padx=(10, 0))
    tk.Entry(app.cucaracha_dyn_frame, textvariable=app.cucaracha_font_size_max_var, width=4).pack(side=tk.LEFT)
    Tooltip(rb_fixed, text="La taille reste celle définie ci-dessus. Si le texte ne rentre pas, il est tronqué.")
    Tooltip(rb_auto,
            text="La taille est réduite automatiquement (pas de 0.5pt) jusqu'à ce que le texte tienne dans la boîte,\n"
                 "avec la valeur \"Min\" comme plancher.")

    # --- Widgets pour le type "Image" ---
    app.cucaracha_image_entry = tk.Entry(app.cucaracha_frame, textvariable=app.cucaracha_value_var)
    app.cucaracha_image_button = tk.Button(app.cucaracha_frame, text="Parcourir…")
    app.cucaracha_preview = tk.Label(app.cucaracha_frame, text="Aucun aperçu", relief="sunken", padx=5, pady=5)

    Tooltip(app.cucaracha_image_entry, text="Chemin vers le fichier image à afficher dans la boîte.")

    r += 1
    ui_row['r'] = r


def _create_cover_section(parent, app, ui_row):
    """Crée la section pour les informations de couverture."""
    r = ui_row['r']
    cover_frame = ttk.LabelFrame(parent, text="Informations de couverture", padding="10")
    cover_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    cover_frame.columnconfigure(1, weight=1)

    # Ligne 0 - Case à cocher
    app.cover_checkbox = tk.Checkbutton(cover_frame, text="Avec couv' (générer la page de couverture)",
                                        variable=app.generate_cover_var)
    app.cover_checkbox.grid(row=0, column=0, columnspan=3, sticky="w", pady=2)

    # 1. On crée le cadre qui sert de zone de dépôt.
    cover_drop_zone = ttk.Frame(cover_frame, relief="sunken", borderwidth=2, padding=10)
    cover_drop_zone.grid(row=1, column=0, columnspan=3, sticky="ew", padx=5, pady=5)
    cover_drop_zone.columnconfigure(0, weight=1)  # Colonne pour le texte/bouton
    cover_drop_zone.columnconfigure(1, weight=2)  # Colonne pour l'aperçu, plus large

    # 2. On crée le conteneur pour le texte et le bouton (partie gauche)
    left_pane = ttk.Frame(cover_drop_zone)
    left_pane.grid(row=0, column=0, sticky="nsew")
    left_pane.rowconfigure(1, weight=1)  # Pour centrer le bouton verticalement

    # 3. Le label dynamique (texte ou nom de fichier)
    app.cover_drop_zone_label = ttk.Label(
        left_pane,
        text="Glissez-déposez l'image de couverture ici",
        font=("Arial", 10),
        anchor="center",
        justify="center"
    )
    app.cover_drop_zone_label.pack(pady=5, expand=True)

    # 4. Le bouton "Parcourir"
    app.cover_button = tk.Button(left_pane, text="Choisir une image...")
    app.cover_button.pack(pady=5, expand=True)

    # 5. Le widget d'aperçu (partie droite)
    app.cover_preview = tk.Label(cover_drop_zone, text="Aucun aperçu", relief="groove")
    app.cover_preview.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

    # 6. On applique les bindings de glisser-déposer à toute la zone.
    # On lie l'événement à un NOUVEAU callback : `on_drop_cover_file`.
    cover_drop_zone.drop_target_register(DND_FILES)
    app.cover_drop_zone_label.drop_target_register(DND_FILES)
    left_pane.drop_target_register(DND_FILES)
    app.cover_preview.drop_target_register(DND_FILES)

    cover_drop_zone.dnd_bind('<<Drop>>', lambda event: on_drop_cover_file(app, event))
    app.cover_drop_zone_label.dnd_bind('<<Drop>>', lambda event: on_drop_cover_file(app, event))
    left_pane.dnd_bind('<<Drop>>', lambda event: on_drop_cover_file(app, event))
    app.cover_preview.dnd_bind('<<Drop>>', lambda event: on_drop_cover_file(app, event))

    # Lignes suivantes (décalées)
    tk.Label(cover_frame, text="Auteur Couverture :").grid(row=3, column=0, sticky="e", padx=5, pady=5)
    tk.Entry(cover_frame, textvariable=app.auteur_var).grid(row=3, column=1, columnspan=2, sticky="ew", padx=5, pady=5)
    tk.Label(cover_frame, text="URL auteur couverture :").grid(row=4, column=0, sticky="e", padx=5, pady=5)
    tk.Entry(cover_frame, textvariable=app.auteur_url_var).grid(row=4, column=1, columnspan=2, sticky="ew", padx=5,
                                                                pady=5)

    r += 1
    ui_row['r'] = r


def _create_page_layout_section(parent, app, ui_row):
    """Crée la section pour la mise en page globale."""
    r = ui_row['r']
    page_layout_frame = ttk.LabelFrame(parent, text="Mise en Page Globale", padding="10")
    page_layout_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    page_layout_frame.columnconfigure(1, weight=1)

    lr = 0

    # --- Marge globale ---
    app.margin_label = tk.Label(page_layout_frame, text="Marge globale (mm) :")
    app.margin_label.grid(row=lr, column=0, sticky="w", padx=5, pady=5)

    app.margin_entry = tk.Entry(page_layout_frame, textvariable=app.margin_var, width=10)
    app.margin_entry.grid(row=lr, column=1, sticky="w", padx=5, pady=5)

    Tooltip(app.margin_label,
            text="Définit la marge en millimètres entre le bord de la page A4 et le contenu.\n\nCette valeur est appliquée à toutes les pages.\nUne valeur typique est entre 1 et 5.")
    Tooltip(app.margin_entry,
            text="Définit la marge en millimètres entre le bord de la page A4 et le contenu.\n\nCette valeur est appliquée à toutes les pages.\nUne valeur typique est entre 1 et 5.")

    lr += 1

    # --- Police du corps ---
    body_font_label = tk.Label(page_layout_frame, text="Police du corps :")
    body_font_label.grid(row=lr, column=0, sticky="w", padx=5, pady=5)

    body_font_combo = ttk.Combobox(page_layout_frame, textvariable=app.body_font_name_var,
                                   values=_get_font_options(), width=30)
    body_font_combo.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    app.body_font_preview = _create_font_preview_label(page_layout_frame)
    app.body_font_preview.grid(row=lr, column=2, sticky="w", padx=5, pady=5)
    body_font_combo.bind("<<ComboboxSelected>>",
                         lambda e: _on_font_selected(app, app.body_font_name_var, app.body_font_preview))
    _on_font_selected(app, app.body_font_name_var, app.body_font_preview)
    Tooltip(body_font_label,
            text="Police utilisée pour le corps du texte (événements et dates par défaut).")
    lr += 1

    # --- Taille de police ---
    font_size_label = tk.Label(page_layout_frame, text="Taille de police :")
    font_size_label.grid(row=lr, column=0, sticky="w", padx=5, pady=5)

    font_mode_frame = ttk.Frame(page_layout_frame)
    font_mode_frame.grid(row=lr, column=1, columnspan=2, sticky="w")

    radio_auto = tk.Radiobutton(font_mode_frame, text="Automatique", variable=app.font_size_mode_var, value="auto")
    radio_auto.pack(side=tk.LEFT, padx=5)

    radio_force = tk.Radiobutton(font_mode_frame, text="Forcée", variable=app.font_size_mode_var, value="force")
    radio_force.pack(side=tk.LEFT, padx=5)

    Tooltip(font_size_label,
            text="Choisit le mode de calcul de la taille de police pour le corps de l'agenda (pages 1 & 2).")
    Tooltip(radio_auto,
            text="Mode 'Automatique' :\nL'application calcule la plus grande taille de police possible pour que tout le texte rentre dans les sections dédiées.")
    Tooltip(radio_force,
            text="Mode 'Forcée' :\nUtilise une taille de police fixe que vous définissez.\nSi le texte est trop long, il sera tronqué à la fin.")

    lr += 1

    # --- Widgets conditionnels ---
    app.font_size_forced_label = tk.Label(page_layout_frame, text="Taille forcée (pt) :")
    app.font_size_forced_entry = tk.Entry(page_layout_frame, textvariable=app.font_size_forced_var, width=10)

    Tooltip(app.font_size_forced_label,
            text="Définissez ici la taille de police en points (pt) à utiliser.\nCe champ n'apparaît qu'en mode 'Forcée'.")
    Tooltip(app.font_size_forced_entry,
            text="Définissez ici la taille de police en points (pt) à utiliser.\nCe champ n'apparaît qu'en mode 'Forcée'.")

    app.font_size_forced_row = lr
    lr += 1

    # --- Option "au chapeau" → icône ---
    chapeau_check = tk.Checkbutton(page_layout_frame, text='Remplacer ", au chapeau" par une icône',
                                   variable=app.chapeau_icon_var)
    chapeau_check.grid(row=lr, column=0, columnspan=2, sticky="w", padx=5, pady=5)
    Tooltip(chapeau_check,
            text='Remplace automatiquement ", au chapeau" par une icône de chapeau dans le texte des événements.')
    lr += 1

    # --- Option "0€" → icône ---
    free_check = tk.Checkbutton(page_layout_frame, text='Remplacer ", 0€" par une icône',
                                variable=app.free_icon_var)
    free_check.grid(row=lr, column=0, columnspan=2, sticky="w", padx=5, pady=5)
    Tooltip(free_check,
            text='Remplace automatiquement ", 0€" par une icône "gratuit" dans le texte des événements.')
    lr += 1

    # --- Option : sous-groupement par festival ---
    fest_subgroup_check = tk.Checkbutton(
        page_layout_frame,
        text="Regrouper les événements partageant la même valeur de \"FESTOCHE EVENEMENT\"",
        variable=app.festival_subgroup_enabled_var,
    )
    fest_subgroup_check.grid(row=lr, column=0, columnspan=3, sticky="w", padx=5, pady=5)
    Tooltip(fest_subgroup_check,
            text="Quand plusieurs événements partagent la même date et la même valeur\n"
                 "de la colonne FESTOCHE EVENEMENT, ils sont regroupés sous un\n"
                 "sous-en-tête (italique + bold) portant le nom du festival.\n\n"
                 "Le préfixe 'Festival // ' est alors omis dans chaque ligne événement,\n"
                 "ce qui économise de la place horizontalement.\n\n"
                 "Exemple : 9 événements \"Jazz Tangentes 2026\" sur le même jour\n"
                 "afficheront un seul sous-en-tête \"Jazz Tangentes 2026\" suivi\n"
                 "des 9 événements (sans répétition du nom du festival).")

    r += 1
    ui_row['r'] = r


def _create_inline_images_section(parent, app, ui_row):
    """Crée la section pour les images inline (debug-only)."""
    r = ui_row['r']

    app.inline_images_frame = ttk.LabelFrame(parent, text="Images inline", padding="10")
    app.inline_images_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    app.inline_images_frame.columnconfigure(1, weight=1)

    lr = 0

    # Checkbox pour activer les images inline
    app.inline_images_checkbox = tk.Checkbutton(
        app.inline_images_frame,
        text="Activer les images inline dans le PDF",
        variable=app.inline_images_enabled_var
    )
    app.inline_images_checkbox.grid(row=lr, column=0, columnspan=3, sticky="w", padx=5, pady=5)
    Tooltip(app.inline_images_checkbox,
            text="Active l'insertion d'images directement dans le corps de l'agenda.\n\n"
                 "Les images sont définies dans le fichier Excel avec GENRE = 'img'\n"
                 "et le nom du fichier dans la colonne NOM SPECTACLE.")
    lr += 1

    # Dossier des images
    app.inline_images_dir_label = tk.Label(app.inline_images_frame, text="Dossier images :")
    app.inline_images_dir_label.grid(row=lr, column=0, sticky="e", padx=5, pady=5)
    app.inline_images_dir_entry = tk.Entry(app.inline_images_frame, textvariable=app.inline_images_dir_var)
    app.inline_images_dir_entry.grid(row=lr, column=1, sticky="ew", padx=5, pady=5)
    app.inline_images_dir_button = tk.Button(app.inline_images_frame, text="Parcourir...")
    app.inline_images_dir_button.grid(row=lr, column=2, padx=5, pady=5)
    Tooltip(app.inline_images_dir_label,
            text="Dossier contenant les fichiers images référencés dans le fichier Excel.\n"
                 "Si vide, utilise le dossier par défaut : misenpageur/assets/images/")
    lr += 1

    # Facteur d'échelle
    app.inline_images_scale_label = tk.Label(app.inline_images_frame, text="Échelle (0.0 - 1.0) :")
    app.inline_images_scale_label.grid(row=lr, column=0, sticky="e", padx=5, pady=5)
    app.inline_images_scale_entry = tk.Entry(app.inline_images_frame, textvariable=app.inline_images_scale_var, width=10)
    app.inline_images_scale_entry.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    Tooltip(app.inline_images_scale_label,
            text="Facteur d'échelle des images par rapport à la largeur de la section.\n\n"
                 "0.85 = 85% de la largeur (valeur par défaut)\n"
                 "1.0 = largeur complète de la section\n"
                 "L'image est toujours centrée horizontalement.")
    Tooltip(app.inline_images_scale_entry,
            text="Facteur d'échelle des images (entre 0.1 et 1.0).\nValeur par défaut : 0.85")
    lr += 1

    # Marge avant/après image
    app.inline_images_margin_label = tk.Label(app.inline_images_frame, text="Marge (pt) :")
    app.inline_images_margin_label.grid(row=lr, column=0, sticky="e", padx=5, pady=5)
    app.inline_images_margin_entry = tk.Entry(app.inline_images_frame, textvariable=app.inline_images_margin_var, width=10)
    app.inline_images_margin_entry.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    Tooltip(app.inline_images_margin_label,
            text="Espace en points avant et après chaque image inline.\n\n"
                 "1.0 = marge minimale (valeur par défaut)\n"
                 "0.0 = aucune marge")
    Tooltip(app.inline_images_margin_entry,
            text="Marge en points (pt) avant et après chaque image.\nValeur par défaut : 1.0")
    lr += 1

    # Auto-scale des images trop grandes
    app.inline_images_auto_scale_checkbox = tk.Checkbutton(
        app.inline_images_frame,
        text="Réduire automatiquement les images trop grandes pour une section",
        variable=app.inline_images_auto_scale_var,
    )
    app.inline_images_auto_scale_checkbox.grid(row=lr, column=0, columnspan=3, sticky="w", padx=5, pady=5)
    Tooltip(app.inline_images_auto_scale_checkbox,
            text="Quand activé, une image trop grande pour la section courante\n"
                 "(typiquement une image portrait qui ne rentre pas dans S3/S4)\n"
                 "sera automatiquement réduite pour tenir, en préservant son ratio.\n\n"
                 "Cela évite les coupures brutales et les espaces vides dans les sections,\n"
                 "au prix d'une variation visuelle de la taille de l'image selon sa position.\n\n"
                 "Désactivé par défaut : les images sont toujours rendues à l'échelle configurée,\n"
                 "quitte à déborder ou être sautées.")

    r += 1
    ui_row['r'] = r


def _create_teriaki_experimental_section(parent, app, ui_row):
    """Crée la section des fonctions expérimentales pour le Bidul Teriaki (debug-only)."""
    r = ui_row['r']

    app.teriaki_frame = ttk.LabelFrame(parent, text="Fonctions expérimentales Teriaki", padding="10")
    app.teriaki_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    app.teriaki_frame.columnconfigure(0, weight=1)

    lr = 0

    # Regroupement des dates consécutives
    app.date_grouping_checkbox = tk.Checkbutton(
        app.teriaki_frame,
        text="Regrouper les dates consécutives",
        variable=app.date_grouping_enabled_var,
    )
    app.date_grouping_checkbox.grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    Tooltip(app.date_grouping_checkbox,
            text="Regroupe les événements qui se suivent d'un jour à l'autre\n"
                 "sous un en-tête de date commun.\n\n"
                 "Exemple :\n"
                 "  Samedi 23 Août 2025\n"
                 "  Dimanche 24 Août 2025\n"
                 "devient :\n"
                 "  Samedi 23 & Dimanche 24 Août 2025\n\n"
                 "Les événements restent affichés dans l'ordre chronologique.")
    lr += 1

    # Festival dans l'en-tête de date (expérimental)
    app.festival_in_header_checkbox = tk.Checkbutton(
        app.teriaki_frame,
        text="Déplacer le festival dans l'en-tête de date (expérimental)",
        variable=app.festival_in_date_header_var,
    )
    app.festival_in_header_checkbox.grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    Tooltip(app.festival_in_header_checkbox,
            text="Déplace le contenu de la colonne FESTOCHE/EVENEMENT\n"
                 "dans l'en-tête de date.\n\n"
                 "Exemple :\n"
                 "  Dimanche 24 Août 2025\n"
                 "  ❑ Les Siestes Teriaki // ...\n"
                 "devient :\n"
                 "  Dimanche 24 Août 2025 -- Les Siestes Teriaki\n"
                 "  ❑ ...\n\n"
                 "ATTENTION : fonctionnalité expérimentale. Si plusieurs événements\n"
                 "à la même date ont des festivals différents, seul le premier\n"
                 "apparaît dans l'en-tête.")

    r += 1
    ui_row['r'] = r


# ✨ NOUVEAU v1.4.2 : Section pour les abréviations
def _create_abbreviations_section(parent, app, ui_row):
    """Crée la section pour les abréviations (pour réduire le texte)."""
    r = ui_row['r']

    abbrev_frame = ttk.LabelFrame(parent, text="Abréviations (pour réduire le texte)", padding="10")
    abbrev_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)

    # Description
    desc_label = tk.Label(
        abbrev_frame,
        text="Activez les abréviations pour raccourcir le texte et augmenter la taille de police.\n"
             "Le remplacement préserve la casse d'origine (MAJUSCULE, Capitalisé, minuscule).",
        justify="left",
        wraplength=700
    )
    desc_label.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))

    # Charger les données d'abréviations TOUJOURS depuis abbreviations.yml
    # (on ignore app.abbreviations_data pour éviter d'avoir des versions partielles)
    try:
        from misenpageur.misenpageur.abbreviations import get_default_abbreviations
        abbrev_data = get_default_abbreviations()
        print(f"[DEBUG] Chargé {len(abbrev_data)} abréviations dans l'interface GUI")
        if abbrev_data:
            print(f"[DEBUG] Clés: {', '.join(sorted(abbrev_data.keys())[:5])}{'...' if len(abbrev_data) > 5 else ''}")
    except ImportError as e:
        # Fallback si le module n'existe pas (ne devrait jamais arriver)
        print(f"[ERREUR] Impossible d'importer le module abbreviations: {e}")
        abbrev_data = {}
    except Exception as e:
        print(f"[ERREUR] Erreur lors du chargement des abréviations: {e}")
        abbrev_data = {}

    if not abbrev_data:
        tk.Label(abbrev_frame, text="Aucune abréviation disponible", fg="red").grid(
            row=1, column=0, columnspan=4, sticky="w", pady=10
        )
        r += 1
        ui_row['r'] = r
        return

    # Initialiser le dictionnaire pour stocker les variables
    app.abbreviation_vars = {}

    # Créer les checkboxes en 4 colonnes (sans scrollbar)
    keys = list(abbrev_data.keys())
    num_cols = 4
    rows_per_col = (len(keys) + num_cols - 1) // num_cols  # Arrondi supérieur

    for i, key in enumerate(keys):
        data = abbrev_data[key]
        if isinstance(data, dict):
            description = data.get("description", key)
            enabled = data.get("enabled", False)
        else:
            description = key
            enabled = False

        # Créer la variable BooleanVar
        var = tk.BooleanVar(value=enabled)
        app.abbreviation_vars[key] = var

        # Calcul position : 4 colonnes
        col = i // rows_per_col
        row_in_grid = (i % rows_per_col) + 1  # +1 pour sauter la description

        cb = tk.Checkbutton(abbrev_frame, text=description, variable=var)
        cb.grid(row=row_in_grid, column=col, sticky="w", padx=10, pady=2)

    # Boutons Tout activer / Tout désactiver
    buttons_frame = ttk.Frame(abbrev_frame)
    buttons_frame.grid(row=rows_per_col + 1, column=0, columnspan=4, sticky="w", pady=(10, 0))

    app.abbrev_select_all_btn = tk.Button(buttons_frame, text="✓ Tout activer")
    app.abbrev_select_all_btn.pack(side=tk.LEFT, padx=5)

    app.abbrev_deselect_all_btn = tk.Button(buttons_frame, text="✗ Tout désactiver")
    app.abbrev_deselect_all_btn.pack(side=tk.LEFT, padx=5)

    r += 1
    ui_row['r'] = r


def _create_date_sep_section(parent, app, ui_row):
    """Crée la section pour la configuration des dates."""
    r = ui_row['r']
    date_sep_frame = ttk.LabelFrame(parent, text="Configuration des dates", padding="10")
    date_sep_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    date_sep_frame.columnconfigure(1, weight=1)

    lr = 0
    tk.Label(date_sep_frame, text="Type de séparateur :").grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    date_sep_radios = ttk.Frame(date_sep_frame)
    date_sep_radios.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    lr += 1

    app.date_spacing_label = tk.Label(date_sep_frame, text="Espace avant/après date (pt) :")
    app.date_spacing_label.grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    app.date_spacing_entry = tk.Entry(date_sep_frame, textvariable=app.date_spacing_var, width=10)
    app.date_spacing_entry.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    lr += 1

    # Alignement du texte
    tk.Label(date_sep_frame, text="Alignement :").grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    align_frame = ttk.Frame(date_sep_frame)
    align_frame.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    tk.Radiobutton(align_frame, text="Gauche", variable=app.date_align_var, value="left").pack(side=tk.LEFT)
    tk.Radiobutton(align_frame, text="Centré", variable=app.date_align_var, value="center").pack(side=tk.LEFT, padx=10)
    tk.Radiobutton(align_frame, text="Droite", variable=app.date_align_var, value="right").pack(side=tk.LEFT)
    lr += 1

    # Police des dates
    tk.Label(date_sep_frame, text="Police des dates :").grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    date_font_values = ["(Identique au corps)"] + _get_font_options()
    date_font_combo = ttk.Combobox(date_sep_frame, textvariable=app.date_font_name_var,
                                   values=date_font_values, width=30)
    date_font_combo.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    app.date_font_preview = _create_font_preview_label(date_sep_frame)
    app.date_font_preview.grid(row=lr, column=2, sticky="w", padx=5, pady=5)
    date_font_combo.bind("<<ComboboxSelected>>",
                         lambda e: _on_font_selected(app, app.date_font_name_var, app.date_font_preview))
    _on_font_selected(app, app.date_font_name_var, app.date_font_preview)
    lr += 1

    # Style du texte (gras / italique)
    tk.Label(date_sep_frame, text="Style du texte :").grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    style_frame = ttk.Frame(date_sep_frame)
    style_frame.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    tk.Checkbutton(style_frame, text="Gras", variable=app.date_bold_var).pack(side=tk.LEFT)
    tk.Checkbutton(style_frame, text="Italique", variable=app.date_italic_var).pack(side=tk.LEFT, padx=10)
    lr += 1

    # Couleur du texte des dates
    tk.Label(date_sep_frame, text="Couleur du texte :").grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    date_color_frame = ttk.Frame(date_sep_frame)
    date_color_frame.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    app.date_color_preview = tk.Label(date_color_frame, text="    ",
                                      bg=app.date_color_var.get(), relief="sunken")
    app.date_color_preview.pack(side=tk.LEFT, padx=(0, 5))
    app.date_color_btn = tk.Button(date_color_frame, text="…", width=3)
    app.date_color_btn.pack(side=tk.LEFT)
    Tooltip(app.date_color_btn, text="Choisir la couleur du texte des dates")
    lr += 1

    # Étiquette "Bidul #xxx" à gauche de la date (si alignée à droite)
    app.bidul_label_checkbox = tk.Checkbutton(
        date_sep_frame,
        text='Afficher "Bidul #xxx" à gauche de la date (si alignée à droite)',
        variable=app.bidul_label_enabled_var,
    )
    app.bidul_label_checkbox.grid(row=lr, column=0, columnspan=2, sticky="w", padx=5, pady=5)
    Tooltip(app.bidul_label_checkbox,
            text='Affiche "Bidul #xxx" en alignement gauche, sur la même ligne\n'
                 "que la date (qui doit être alignée à droite).\n\n"
                 "xxx prend la valeur de la colonne BIDUL du fichier Excel.")
    lr += 1

    # Couleur du label Bidul
    tk.Label(date_sep_frame, text="Couleur 'Bidul #xxx' :").grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    bidul_color_frame = ttk.Frame(date_sep_frame)
    bidul_color_frame.grid(row=lr, column=1, sticky="w", padx=5, pady=5)
    app.bidul_label_color_preview = tk.Label(bidul_color_frame, text="    ",
                                             bg=app.bidul_label_color_var.get(), relief="sunken")
    app.bidul_label_color_preview.pack(side=tk.LEFT, padx=(0, 5))
    app.bidul_label_color_btn = tk.Button(bidul_color_frame, text="…", width=3)
    app.bidul_label_color_btn.pack(side=tk.LEFT)
    Tooltip(app.bidul_label_color_btn, text="Couleur du texte de l'étiquette 'Bidul #xxx'")
    lr += 1

    # Création du cadre de couleur (sera géré par un callback)
    app.date_box_colors_frame = ttk.Frame(date_sep_frame)

    # --- Widgets pour la couleur de fond (on garde) ---
    app.back_color_label = tk.Label(app.date_box_colors_frame, text="Couleur de fond :")
    app.back_color_preview = tk.Label(app.date_box_colors_frame, text="    ", bg=app.date_box_back_color_var.get(),
                                      relief="sunken")
    app.back_color_btn = tk.Button(app.date_box_colors_frame, text="…", width=3)

    # Placer les widgets de couleur de fond dans leur grille
    app.back_color_label.grid(row=0, column=0, sticky="w", padx=(0, 5))
    app.back_color_preview.grid(row=0, column=1, sticky="w")
    app.back_color_btn.grid(row=0, column=2, sticky="w", padx=5)

    app.date_box_colors_row = lr  # On stocke la ligne pour le callback

    # Création des boutons radio
    tk.Radiobutton(date_sep_radios, text="Aucun", variable=app.date_separator_var, value="aucun").pack(side=tk.LEFT)
    tk.Radiobutton(date_sep_radios, text="Ligne", variable=app.date_separator_var, value="ligne").pack(side=tk.LEFT,
                                                                                                       padx=10)
    tk.Radiobutton(date_sep_radios, text="Box", variable=app.date_separator_var, value="box").pack(side=tk.LEFT)

    r += 1
    ui_row['r'] = r


def _create_poster_section(parent, app, ui_row):
    """Crée la section pour les paramètres du poster."""
    r = ui_row['r']
    layout_frame = ttk.LabelFrame(parent, text="Paramètres de mise en page (Poster)", padding="10")
    layout_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    layout_frame.columnconfigure(1, weight=1)

    tk.Label(layout_frame, text="Titre du poster :").grid(row=0, column=0, sticky="w", padx=5, pady=5)
    tk.Entry(layout_frame, textvariable=app.poster_title_var).grid(row=0, column=1, sticky="ew", padx=5, pady=5)

    tk.Label(layout_frame, text="Design du poster :").grid(row=1, column=0, sticky="w", padx=5, pady=5)
    design_frame = ttk.Frame(layout_frame)
    design_frame.grid(row=1, column=1, sticky="w", padx=5, pady=5)

    # Création des widgets conditionnels (slider alpha)
    app.alpha_label = tk.Label(layout_frame, text="Transparence du voile blanc :")
    app.alpha_scale_frame = ttk.Frame(layout_frame)
    alpha_scale = ttk.Scale(app.alpha_scale_frame, from_=0.0, to=1.0, orient=tk.HORIZONTAL, variable=app.alpha_var)
    alpha_scale.pack(side=tk.LEFT, fill=tk.X, expand=True)
    app.alpha_value_label = ttk.Label(app.alpha_scale_frame, text=f"{int(app.alpha_var.get() * 100)}%")
    app.alpha_value_label.pack(side=tk.LEFT, padx=(5, 0))
    app.alpha_slider_row = 2  # On stocke la ligne pour le callback

    tk.Radiobutton(design_frame, text="Image au centre", variable=app.poster_design_var, value=0).pack(side=tk.LEFT,
                                                                                                       padx=5)
    tk.Radiobutton(design_frame, text="Image en fond", variable=app.poster_design_var, value=1).pack(side=tk.LEFT,
                                                                                                     padx=5)

    app.safety_factor_label = tk.Label(layout_frame, text="Facteur de sécurité police :")
    app.safety_factor_label.grid(row=3, column=0, sticky="w", padx=5, pady=5)
    app.safety_factor_entry = tk.Entry(layout_frame, textvariable=app.safety_factor_var, width=10)
    app.safety_factor_entry.grid(row=3, column=1, sticky="w", padx=5, pady=5)

    r += 1
    ui_row['r'] = r


def _create_stories_section(parent, app, ui_row):
    """Crée la section pour les paramètres des Stories Instagram."""
    r = ui_row['r']
    stories_frame = ttk.LabelFrame(parent, text="Préparation de la story Instagram", padding="10")
    stories_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    stories_frame.columnconfigure(1, weight=1)

    lr = 0  # Ligne locale

    # --- Police ---
    tk.Label(stories_frame, text="Police :").grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    font_frame = ttk.Frame(stories_frame)
    font_frame.grid(row=lr, column=1, sticky="w")
    stories_font_combo = ttk.Combobox(font_frame, textvariable=app.stories_font_name_var,
                                      values=_get_font_options(), width=30)
    stories_font_combo.pack(side=tk.LEFT, padx=5)
    app.stories_font_preview = _create_font_preview_label(font_frame)
    app.stories_font_preview.pack(side=tk.LEFT, padx=(0, 10))
    stories_font_combo.bind("<<ComboboxSelected>>",
                            lambda e: _on_font_selected(app, app.stories_font_name_var, app.stories_font_preview))
    _on_font_selected(app, app.stories_font_name_var, app.stories_font_preview)
    tk.Label(font_frame, text="Taille (pt) :").pack(side=tk.LEFT, padx=(10, 5))
    tk.Entry(font_frame, textvariable=app.stories_font_size_var, width=5).pack(side=tk.LEFT)
    lr += 1

    # --- Couleur de la police ---
    tk.Label(stories_frame, text="Couleur de la police :").grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    font_color_frame = ttk.Frame(stories_frame)
    font_color_frame.grid(row=lr, column=1, sticky="w")
    app.stories_font_color_preview = tk.Label(font_color_frame, text="    ", bg=app.stories_font_color_var.get(),
                                              relief="sunken")
    app.stories_font_color_preview.pack(side=tk.LEFT, padx=5)
    app.stories_font_color_button = tk.Button(font_color_frame, text="Choisir…")
    app.stories_font_color_button.pack(side=tk.LEFT)
    lr += 1

    # --- Type de fond ---
    tk.Label(stories_frame, text="Fond :").grid(row=lr, column=0, sticky="w", padx=5, pady=5)
    bg_type_frame = ttk.Frame(stories_frame)
    bg_type_frame.grid(row=lr, column=1, sticky="w")
    tk.Radiobutton(bg_type_frame, text="Couleur unie", variable=app.stories_bg_type_var, value="color").pack(
        side=tk.LEFT, padx=5)
    tk.Radiobutton(bg_type_frame, text="Image", variable=app.stories_bg_type_var, value="image").pack(side=tk.LEFT,
                                                                                                      padx=5)
    lr += 1

    # --- Widgets conditionnels pour le fond ---
    app.stories_bg_row = lr

    # Cadre pour la couleur
    app.stories_bg_color_frame = ttk.Frame(stories_frame)
    app.stories_bg_color_preview = tk.Label(app.stories_bg_color_frame, text="    ", bg=app.stories_bg_color_var.get(),
                                            relief="sunken")
    app.stories_bg_color_preview.pack(side=tk.LEFT, padx=5)
    app.stories_bg_color_button = tk.Button(app.stories_bg_color_frame, text="Choisir…")
    app.stories_bg_color_button.pack(side=tk.LEFT)

    # Cadre pour l'image
    app.stories_bg_image_frame = ttk.Frame(stories_frame)
    tk.Entry(app.stories_bg_image_frame, textvariable=app.stories_bg_image_var, width=40).pack(side=tk.LEFT, fill=tk.X,
                                                                                               expand=True)
    app.stories_bg_image_button = tk.Button(app.stories_bg_image_frame, text="Parcourir…")
    app.stories_bg_image_button.pack(side=tk.LEFT, padx=5)

    # Cadre pour le slider alpha (partagé par l'image)
    app.stories_alpha_frame = ttk.Frame(stories_frame)
    tk.Label(app.stories_alpha_frame, text="Transparence du voile :").pack(side=tk.LEFT, padx=5)
    ttk.Scale(app.stories_alpha_frame, from_=0.0, to=1.0, orient=tk.HORIZONTAL, variable=app.stories_alpha_var).pack(
        side=tk.LEFT, fill=tk.X, expand=True)
    app.stories_alpha_value_label = ttk.Label(app.stories_alpha_frame,
                                              text=f"{int(app.stories_alpha_var.get() * 100)}%")
    app.stories_alpha_value_label.pack(side=tk.LEFT, padx=(5, 0))

    r += 1
    ui_row['r'] = r


def _create_output_section(parent, app, ui_row):
    """Crée la section pour les fichiers de sortie."""
    r = ui_row['r']
    output_frame = ttk.LabelFrame(parent, text="Fichiers de sortie", padding="10")
    output_frame.grid(row=r, column=0, columnspan=3, sticky="ew", pady=10)
    output_frame.columnconfigure(1, weight=1)

    # Checkbox pour générer HTML (row 0)
    app.generate_html_checkbox = tk.Checkbutton(
        output_frame, text="Générer les fichiers HTML (biduleur et agenda)",
        variable=app.generate_html_var)
    app.generate_html_checkbox.grid(row=0, column=0, columnspan=3, sticky="w", padx=5, pady=5)

    # HTML (debug-only, visible quand checkbox cochée, row 1)
    app.html_label = tk.Label(output_frame, text="HTML (biduleur) :")
    app.html_label.grid(row=1, column=0, sticky="e", padx=5, pady=5)
    app.html_entry = tk.Entry(output_frame, textvariable=app.html_var)
    app.html_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
    app.html_save_button = tk.Button(output_frame, text="…", width=3)
    app.html_save_button.grid(row=1, column=2, padx=5, pady=5)

    # HTML Agenda (debug-only, visible quand checkbox cochée, row 2)
    app.agenda_label = tk.Label(output_frame, text="HTML Agenda :")
    app.agenda_label.grid(row=2, column=0, sticky="e", padx=5, pady=5)
    app.agenda_entry = tk.Entry(output_frame, textvariable=app.agenda_var)
    app.agenda_entry.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
    app.agenda_save_button = tk.Button(output_frame, text="…", width=3)
    app.agenda_save_button.grid(row=2, column=2, padx=5, pady=5)

    # PDF (row 3)
    tk.Label(output_frame, text="PDF (misenpageur) :").grid(row=3, column=0, sticky="e", padx=5, pady=5)
    tk.Entry(output_frame, textvariable=app.pdf_var).grid(row=3, column=1, sticky="ew", padx=5, pady=5)
    app.pdf_save_button = tk.Button(output_frame, text="…", width=3)
    app.pdf_save_button.grid(row=3, column=2, padx=5, pady=5)

    # Split PDF (row 4)
    tk.Checkbutton(output_frame, text="Générer un PDF par page (en plus du PDF complet)",
                   variable=app.split_pdf_var).grid(
        row=4, column=0, columnspan=3, sticky="w", padx=5, pady=5)

    # Fichiers d'impression (row 5)
    tk.Checkbutton(output_frame, text="Créer fichiers d'impression (logos optimisés pour impression)",
                   variable=app.print_pdf_var).grid(
        row=5, column=0, columnspan=3, sticky="w", padx=5, pady=5)

    # SVG (row 6-7)
    tk.Checkbutton(output_frame, text="Générer des SVG éditables (pour Inkscape)", variable=app.generate_svg_var).grid(
        row=6, column=0, columnspan=3, sticky="w", padx=5, pady=5)
    tk.Label(output_frame, text="Dossier SVG :").grid(row=7, column=0, sticky="e", padx=5, pady=5)
    tk.Entry(output_frame, textvariable=app.svg_output_var).grid(row=7, column=1, sticky="ew", padx=5, pady=5)
    app.svg_output_button = tk.Button(output_frame, text="…", width=3)
    app.svg_output_button.grid(row=7, column=2, padx=5, pady=5)

    # Stories (row 8-9)
    tk.Checkbutton(output_frame, text="Générer les images pour les Stories Instagram",
                   variable=app.generate_stories_var).grid(
        row=8, column=0, columnspan=3, sticky="w", padx=5, pady=5)
    tk.Label(output_frame, text="Dossier Stories :").grid(row=9, column=0, sticky="e", padx=5, pady=5)
    tk.Entry(output_frame, textvariable=app.stories_output_var).grid(row=9, column=1, sticky="ew", padx=5, pady=5)
    app.stories_output_button = tk.Button(output_frame, text="…", width=3)
    app.stories_output_button.grid(row=9, column=2, padx=5, pady=5)

    r += 1
    ui_row['r'] = r