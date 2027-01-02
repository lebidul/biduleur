"""Déclaration unique de tous les réglages de Le Truc (clé = paramètre de run_pipeline)."""
from dataclasses import asdict, dataclass, replace
from typing import Any


@dataclass(frozen=True)
class Field:
    key: str
    type: str
    group: str
    label: str = ""
    help: str = ""
    default: Any = None
    cfg: tuple[str, ...] | None = None
    choices: tuple[str, ...] = ()
    level: str = "normal"
    visible_if: dict | None = None
    required: bool = False


# Groupes affichés dans le panneau avancé (ordre = ordre des onglets).
GROUPS: dict[str, str] = {
    "mise_en_page": "Mise en page",
    "dates": "Dates",
    "cucaracha": "Cucaracha",
    "sorties": "Sorties",
    "expert": "Expert",
}
# Groupes rendus à la main sur l'écran principal : "main", "stories".
# Onglets spéciaux (non générés depuis FIELDS) : "Abréviations", "WordPress".

_SEP_BOX = {"key": "date_separator_type", "equals": "box"}
_CUCA_AUTO = {"key": "cucaracha_font_size_mode", "equals": "auto"}

FIELDS: list[Field] = [
    # ---- écran principal ----
    Field("input_file", "file", "main", "Fichier du mois", required=True, default=""),
    Field("input_file_2", "file", "main", "2ᵉ fichier (Bidul d'été)", default=""),
    Field("summer_mode", "bool", "main", "Mode Bidul d'été", default=False, cfg=("summer_mode",)),
    Field("summer_separator_style", "choice", "main", "Séparation des mois", default="banner",
          choices=("banner", "inline"), cfg=("summer_separator_style",)),
    Field("generate_cover", "bool", "mise_en_page", "Avec couverture", default=True),
    Field("cover_image", "file", "main", "Image de couverture", default="", cfg=("cover_image",)),
    Field("auteur_couv", "str", "main", "Auteur(e) de la couv", default="", cfg=("auteur_couv",)),
    Field("auteur_couv_url", "str", "main", "URL de l'auteur", default="", cfg=("auteur_couv_url",)),
    Field("cucaracha_type", "choice", "main", "Cucaracha", default="none",
          choices=("none", "text", "image"), cfg=("cucaracha_box", "content_type")),
    Field("cucaracha_value", "text", "main", "Contenu du Cucaracha", default="",
          cfg=("cucaracha_box", "content_value")),
    Field("poster_title", "str", "main", "Titre du poster", required=True, default="",
          cfg=("poster", "title")),
    Field("font_size_mode", "choice", "main", "Taille de police", default="auto",
          choices=("auto", "forced"), cfg=("font_size_mode",)),
    Field("font_size_forced", "float", "main", "Taille forcée (pt)", default=10.0, cfg=("font_size_forced",)),
    Field("print_pdf", "bool", "main", "Fichiers d'impression (pdf + .svg)", default=True),
    Field("generate_agenda_html", "bool", "main", "Agenda HTML", default=False),
    # ---- stories (bloc replié de l'écran principal) ----
    Field("generate_stories", "bool", "stories", "Créer les images Stories", default=True,
          cfg=("stories", "enabled")),
    Field("stories_font_name", "font", "stories", "Police", default="Arial",
          cfg=("stories", "agenda_font_name")),
    Field("stories_font_size", "int", "stories", "Taille", default=45, cfg=("stories", "agenda_font_size")),
    Field("stories_font_color", "color", "stories", "Couleur du texte", default="#000000",
          cfg=("stories", "text_color")),
    Field("stories_bg_type", "choice", "stories", "Fond", default="color", choices=("color", "image"),
          cfg=("stories", "background_type")),
    Field("stories_bg_color", "color", "stories", "Couleur de fond", default="#FFFFFF",
          cfg=("stories", "background_color")),
    Field("stories_bg_image", "file", "stories", "Image de fond", default="",
          cfg=("stories", "background_image")),
    Field("stories_alpha", "float", "stories", "Transparence du voile", default=0.5,
          cfg=("stories", "background_image_alpha")),
    # ---- mise en page ----
    Field("body_font_name", "font", "mise_en_page", "Police du corps", default="Arial Narrow", cfg=("font_name",)),
    Field("chapeau_icon_enabled", "bool", "mise_en_page", "Icône « au chapeau »", default=False,
          cfg=("chapeau_icon_enabled",)),
    Field("free_icon_enabled", "bool", "mise_en_page", "Icône « 0€ »", default=False, cfg=("free_icon_enabled",)),
    Field("festival_subgroup_enabled", "bool", "mise_en_page", "Regrouper par festival", default=False,
          cfg=("festival_subgroup_enabled",)),
    Field("poster_design", "int", "mise_en_page", "Design du poster", default=0, cfg=("poster", "design")),
    Field("background_alpha", "float", "mise_en_page", "Transparence du voile du poster", default=0.85,
          cfg=("poster", "background_image_alpha")),
    Field("page_margin_mm", "float", "mise_en_page", "Marge de page (mm)", default=1.0, level="expert",
          cfg=("pdf_layout", "page_margin_mm")),
    Field("font_size_safety_factor", "float", "mise_en_page", "Facteur de sécurité de la taille", default=1.0,
          level="expert", cfg=("poster", "font_size_safety_factor")),
    # ---- dates ----
    Field("date_separator_type", "choice", "dates", "Séparateur de dates", default="ligne",
          choices=("ligne", "box", "aucun")),
    Field("date_box_back_color", "color", "dates", "Couleur de la boîte", default="#f2f2f2",
          visible_if=_SEP_BOX, cfg=("date_box", "back_color")),
    Field("date_font_name", "font", "dates", "Police des dates", default="(Identique au corps)"),
    Field("date_alignment", "choice", "dates", "Alignement", default="left",
          choices=("left", "center", "right"), cfg=("date_alignment",)),
    Field("date_bold", "bool", "dates", "Gras", default=False, cfg=("date_bold",)),
    Field("date_italic", "bool", "dates", "Italique", default=False, cfg=("date_italic",)),
    Field("date_color", "color", "dates", "Couleur des dates", default="#000000", cfg=("date_color",)),
    Field("bidul_label_enabled", "bool", "dates", "Étiquette « Bidul »", default=False,
          cfg=("bidul_label_enabled",)),
    Field("bidul_label_color", "color", "dates", "Couleur de l'étiquette", default="#000000",
          cfg=("bidul_label_color",), visible_if={"key": "bidul_label_enabled", "equals": True}),
    Field("date_spacing", "float", "dates", "Espacement des dates (pt)", default=4.0, level="expert"),
    # ---- cucaracha ----
    Field("cucaracha_text_font", "font", "cucaracha", "Police du texte", default="Arial",
          cfg=("cucaracha_box", "text_font_name")),
    Field("cucaracha_font_size", "float", "cucaracha", "Taille (pt)", default=8.0,
          cfg=("cucaracha_box", "text_font_size")),
    Field("cucaracha_font_size_mode", "choice", "cucaracha", "Mode de taille", default="fixed",
          choices=("fixed", "auto"), cfg=("cucaracha_box", "text_font_size_mode")),
    Field("cucaracha_font_size_min", "float", "cucaracha", "Taille minimale (pt)", default=5.0,
          visible_if=_CUCA_AUTO, cfg=("cucaracha_box", "text_font_size_min")),
    Field("cucaracha_font_size_max", "float", "cucaracha", "Taille maximale (pt)", default=20.0,
          visible_if=_CUCA_AUTO, cfg=("cucaracha_box", "text_font_size_max")),
    # ---- sorties ----
    Field("split_pdf", "bool", "sorties", "Un PDF par page", default=False),
    Field("svg_pdf", "bool", "sorties", "Créer aussi les SVG du PDF normal (hors impression)", default=False),
    Field("generate_html", "bool", "sorties", "Créer aussi le fichier HTML intermédiaire", default=False),
    Field("out_pdf", "savefile", "sorties", "Fichier PDF", default="", required=True, cfg=("output_pdf",)),
    Field("out_html", "savefile", "sorties", "Fichier HTML", default=""),
    Field("out_agenda_html", "savefile", "sorties", "Fichier HTML de l'agenda", default=""),
    Field("out_svg_dir", "dir", "sorties", "Dossier des SVG", default="", cfg=("output_svg_dir",)),
    Field("stories_output_dir", "dir", "sorties", "Dossier des Stories", default="",
          cfg=("stories_output_dir",)),
    # ---- expert ----
    Field("debug_mode", "bool", "expert", "Mode debug (fichiers intermédiaires)", default=False,
          level="expert", cfg=("debug_mode",)),
    Field("ours_background_png", "file", "expert", "Ours : image de fond", default="", level="expert",
          cfg=("section_1", "ours_background_png")),
    Field("ours_layout", "choice", "expert", "Ours : disposition", default="svg", level="expert",
          choices=("svg", "png"), cfg=("ours_layout",)),
    Field("ours_svg_file", "file", "expert", "Ours : fichier SVG", default="misenpageur/assets/ours/ours.svg", level="expert",
          cfg=("ours_svg_file",)),
    Field("logos_dir", "dir", "expert", "Logos : dossier", default="", level="expert", cfg=("logos_dir",)),
    Field("logos_layout", "choice", "expert", "Logos : disposition", default="svg", level="expert",
          choices=("svg", "colonnes", "optimise"), cfg=("logos_layout",)),
    Field("logos_padding_mm", "float", "expert", "Logos : espacement (mm)", default=1.0, level="expert",
          cfg=("logos_padding_mm",)),
    Field("logos_svg_file", "file", "expert", "Logos : fichier SVG", default="misenpageur/assets/logos.svg", level="expert",
          cfg=("logos_svg_file",)),
    Field("logos_print_svg_file", "file", "expert", "Logos : SVG d'impression", default="misenpageur/assets/logos.impression.svg", level="expert",
          cfg=("logos_print_svg_file",)),
    Field("inline_images_enabled", "bool", "expert", "Images dans le corps", default=False, level="expert",
          cfg=("inline_images_enabled",)),
    Field("inline_images_dir", "dir", "expert", "Images : dossier", default="", level="expert",
          cfg=("inline_images_dir",)),
    Field("inline_images_scale", "float", "expert", "Images : échelle", default=0.85, level="expert",
          cfg=("inline_images_scale",)),
    Field("inline_images_margin", "float", "expert", "Images : marge (pt)", default=1.0, level="expert",
          cfg=("inline_images_margin",)),
    Field("inline_images_auto_scale", "bool", "expert", "Images : échelle automatique", default=False,
          level="expert", cfg=("inline_images_auto_scale",)),
    Field("date_grouping_enabled", "bool", "expert", "Expérimental : regrouper les dates", default=False,
          level="expert", cfg=("date_grouping_enabled",)),
    Field("festival_in_date_header", "bool", "expert", "Expérimental : festival dans l'en-tête de date",
          default=False, level="expert", cfg=("festival_in_date_header",)),
]

_HELP: dict[str, str] = {
    "generate_cover": "Décochez pour créer le Bidul sans page de couverture (les champs couverture disparaissent de l'écran principal).",
    "body_font_name": "Police utilisée pour le texte des événements.",
    "chapeau_icon_enabled": "Remplace la mention « au chapeau » par une icône.",
    "free_icon_enabled": "Remplace la mention « gratuit » par une icône 0€.",
    "festival_subgroup_enabled": "Regroupe les événements d'un même festival sous un sous-titre, puis par lieu.",
    "poster_design": "Numéro du design de fond du poster.",
    "background_alpha": "Opacité du voile blanc posé sur l'image de fond (0 = transparent, 1 = opaque).",
    "page_margin_mm": "Marge autour de la page, en millimètres.",
    "font_size_safety_factor": "Multiplie la taille de police calculée automatiquement (1 = aucune réduction).",
    "date_separator_type": "Séparation visuelle entre deux dates : ligne, boîte colorée ou rien.",
    "date_box_back_color": "Couleur de fond de la boîte autour des dates.",
    "date_font_name": "Police des dates ; « (Identique au corps) » reprend celle du texte.",
    "date_alignment": "Alignement des dates dans la colonne.",
    "bidul_label_enabled": "Affiche une étiquette « Bidul » sur les événements concernés.",
    "date_spacing": "Espace avant et après chaque date, en points.",
    "cucaracha_text_font": "Police du texte de l'encart Cucaracha.",
    "cucaracha_font_size": "Taille du texte du Cucaracha en mode fixe.",
    "cucaracha_font_size_mode": "Fixe : taille ci-dessus. Auto : le texte est ajusté entre min et max.",
    "split_pdf": "Crée un fichier PDF par page en plus du PDF complet.",
    "svg_pdf": "Crée aussi les SVG éditables du PDF normal (les SVG d'impression sont déjà créés avec les fichiers d'impression).",
    "generate_html": "Conserve aussi le fichier HTML intermédiaire (celui qui sert à composer le PDF).",
    "out_pdf": "Chemin du PDF créé (déduit du fichier d'entrée tant que vous n'y touchez pas).",
    "debug_mode": "Conserve des fichiers intermédiaires horodatés pour diagnostiquer un problème.",
    "ours_layout": "Disposition des mentions légales (« ours »).",
    "logos_layout": "Disposition des logos : fichier SVG, colonnes ou optimisée.",
    "logos_padding_mm": "Espace entre les logos, en millimètres.",
    "inline_images_enabled": "Autorise les images dans le corps de l'agenda (GENRE = img dans Excel).",
    "inline_images_scale": "Largeur des images en fraction de la largeur de section.",
    "inline_images_margin": "Marge avant et après chaque image, en points.",
    "inline_images_auto_scale": "Ajuste automatiquement la taille des images.",
    "date_grouping_enabled": "Fonction expérimentale : regroupe des dates voisines.",
    "festival_in_date_header": "Fonction expérimentale : affiche le festival dans l'en-tête de date.",
}
FIELDS = [replace(f, help=_HELP[f.key]) if f.key in _HELP and not f.help else f for f in FIELDS]

FIELDS_BY_KEY: dict[str, Field] = {f.key: f for f in FIELDS}

# Nom dans _load_cfg_defaults() quand il diffère de la clé du schéma.
_CFG_ALIASES = {"cover_image": "cover", "generate_stories": "stories_enabled",
                "cucaracha_font_size": "cucaracha_text_font_size", "date_spacing": "date_spacing"}


def build_defaults(cfg_defaults: dict | None = None) -> dict:
    """Valeur par défaut de chaque réglage, surchargée par config.yml (via _load_cfg_defaults)."""
    cfg_defaults = cfg_defaults or {}
    out = {f.key: f.default for f in FIELDS}
    for f in FIELDS:
        src = _CFG_ALIASES.get(f.key, f.key)
        if src in cfg_defaults and cfg_defaults[src] is not None:
            val = cfg_defaults[src]
            if f.type == "float":
                try:
                    val = float(val)
                except (TypeError, ValueError):
                    continue
            out[f.key] = val
    if "skip_cover" in cfg_defaults:
        out["generate_cover"] = not cfg_defaults["skip_cover"]
    if out.get("input_file_2") is None:
        out["input_file_2"] = ""
    return out


def schema_for_js() -> list[dict]:
    return [asdict(f) for f in FIELDS]
