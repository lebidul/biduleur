# misenpageur/misenpageur/config.py
import os
import yaml
from dataclasses import dataclass, field

import logging
log = logging.getLogger(__name__)

from typing import Optional, Dict, Any, List

# Note v1.4.2 : Les abréviations sont maintenant dans abbreviations.yml
# Ce fichier ne gère plus les abréviations


# ==================== DÉFINITIONS CENTRALISÉES ====================
@dataclass
class BulletConfig:
    show_event_bullet: bool = True
    event_bullet_replacement: str | None = None
    event_hanging_indent: float = 10.0
    bullet_text_indent: float = -3.0
    bullet_size_ratio: float = 0.8  # Ratio taille puce / taille texte (0.8 = 80%)


@dataclass
class PosterConfig:
    enabled: bool = False
    design: int = 0
    title: str = "L'AGENDA COMPLET"
    font_name_title: str = "Helvetica-Bold"
    title_logo_path: Optional[str] = None
    title_back_color: str = "#7F7F7F"
    font_size_title: float = 36.0
    font_size_min: float = 6.0
    font_size_max: float = 10.0
    font_size_safety_factor: float = 1.0
    background_image_alpha: float = 0.85
    date_spaceBefore: float = 2.0
    date_spaceAfter: float = 2.0


@dataclass
class PackingStrategy:
    """Définit la stratégie à utiliser pour l'arrangement des logos."""
    algorithm: str = 'Global'
    sort_algo: str = 'AREA'


@dataclass
class Config:
    # --- Paths ---
    input_file: Optional[str] = None
    input_html: str = "input.html"
    output_pdf: str = "output.pdf"
    output_svg_dir: Optional[str] = None
    generate_svg: bool = True
    stories_output_dir: Optional[str] = None
    cover_image: Optional[str] = None
    auteur_couv: Optional[str] = None
    auteur_couv_url: Optional[str] = None
    logos_dir: str = "assets/logos"
    logos_layout: str = "svg"
    logos_padding_mm: float = 1.0
    logos_svg_file: Optional[str] = "misenpageur/assets/logos.svg"
    logos_print_svg_file: Optional[str] = "misenpageur/assets/logos.impression.svg"
    logos_svg_fill_height: bool = False
    logo_hyperlinks: List[Dict[str, str]] = field(default_factory=list)
    ours_layout: str = "svg"
    ours_svg_file: Optional[str] = "misenpageur/assets/ours/ours.svg"
    chapeau_icon_enabled: bool = False
    free_icon_enabled: bool = False
    ours_md: str = "assets/ours/ours.md"
    ours_svg: str = "assets/ours/ours_template.svg"
    nobr_file: str = "assets/textes/nobr.txt"

    # --- Font & Layout ---
    font_name: str = "ArialNarrow"
    font_size_mode: str = "auto"  # "auto" ou "forced"
    font_size_forced: float = 10.0
    font_size_min: float = 8.0
    font_size_max: float = 12.0
    # Recherche de la taille optimale (pages 1-2) : précision, plage et pas du balayage vers le haut
    font_fit_epsilon: float = 0.005
    font_fit_scan_range: float = 0.4
    font_fit_scan_step: float = 0.02
    leading_stretch_enabled: bool = True
    leading_stretch_max: float = 0.05
    leading_ratio: float = 1.15
    inner_padding: float = 10.0
    split_min_gain_ratio: float = 0.10

    # --- Spacing ---
    date_spaceBefore: float = 6.0
    date_spaceAfter: float = 3.0
    event_spaceBefore: float = 1.0
    event_spaceAfter: float = 1.0

    # --- Date style ---
    date_font_name: str | None = None  # None = hériter du corps
    date_bold: bool = False
    date_italic: bool = False
    date_alignment: str = "left"  # "left", "center", "right"
    date_color: str = "#000000"   # Couleur de police des dates (hex)

    # --- Étiquette "Bidul #xxx" à gauche de la date (si alignement droite) ---
    bidul_label_enabled: bool = False
    bidul_label_color: str = "#000000"
    bidul_label_format: str = "Bidul #{num}"

    # --- Sous-groupement par festival (date + festival -> sous-en-tête) ---
    festival_subgroup_enabled: bool = False

    # --- Bullets ---
    show_event_bullet: bool = True
    event_bullet_replacement: Optional[str] = None
    event_hanging_indent: float = 10.0
    bullet_text_indent: float = -3.0
    bullet_size_ratio: float = 0.8  # Ratio taille puce / taille texte (0.8 = 80%)

    packing_strategy: PackingStrategy = field(default_factory=PackingStrategy)

    # --- Dictionnaires pour les configs complexes ---
    date_box: Dict[str, Any] = field(default_factory=dict)
    date_line: Dict[str, Any] = field(default_factory=dict)
    prepress: Dict[str, Any] = field(default_factory=dict)
    section_1: Dict[str, Any] = field(default_factory=dict)
    pdf_layout: Dict[str, Any] = field(default_factory=dict)
    poster: Dict[str, Any] = field(default_factory=dict)
    stories: Dict[str, Any] = field(default_factory=dict)

    skip_cover: bool = False
    cucaracha_box: Dict[str, Any] = field(default_factory=dict)

    # --- Images inline ---
    inline_images_enabled: bool = False
    inline_images_dir: str = ""
    inline_images_scale: float = 0.85
    inline_images_margin: float = 1.0
    inline_images_auto_scale: bool = False

    # --- Fonctions expérimentales Teriaki ---
    date_grouping_enabled: bool = False
    festival_in_date_header: bool = False

    # --- Mode Bidul d'été (double mois, séparateurs JUILLET/AOÛT, section FESTIVALS) ---
    summer_mode: bool = False
    input_file_2: Optional[str] = None  # 2ᵉ fichier xlsx (optionnel) — fusionné avec le 1er
    summer_separator_style: str = "banner"  # "banner" = gros bandeau MOIS / "inline" = mois ajouté à chaque date

    # --- Debug ---
    debug_mode: bool = False

    # Note : Le champ 'abbreviations' a été supprimé en v1.4.2
    # Les abréviations sont maintenant dans abbreviations.yml

    @classmethod
    def from_yaml(cls, path: str) -> "Config":
        """Charge la configuration depuis un fichier YAML."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f) or {}
            if 'packing_strategy' in data and isinstance(data['packing_strategy'], dict):
                data['packing_strategy'] = PackingStrategy(**data['packing_strategy'])
            return cls.from_dict(data)
        except FileNotFoundError:
            log.warning(f"Fichier de configuration introuvable : {path}. Utilisation des valeurs par défaut.")
            return cls()
        except Exception as e:
            log.error(f"Erreur de lecture du fichier de configuration YAML ({path}): {e}")
            raise

    @classmethod
    def from_json(cls, path: str) -> "Config":
        """Charge la configuration depuis un fichier JSON."""
        import json
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f) or {}
            if 'packing_strategy' in data and isinstance(data['packing_strategy'], dict):
                data['packing_strategy'] = PackingStrategy(**data['packing_strategy'])
            return cls.from_dict(data)
        except FileNotFoundError:
            log.warning(f"Fichier de configuration introuvable : {path}. Utilisation des valeurs par défaut.")
            return cls()
        except Exception as e:
            log.error(f"Erreur de lecture du fichier de configuration JSON ({path}): {e}")
            raise

    @classmethod
    def from_file(cls, path: str) -> "Config":
        """Charge la configuration depuis un fichier YAML ou JSON (détection automatique)."""
        ext = os.path.splitext(path)[1].lower()
        if ext == '.json':
            return cls.from_json(path)
        else:
            return cls.from_yaml(path)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Config":
        """Crée une instance de Config à partir d'un dictionnaire."""
        known_fields = {f.name for f in cls.__dataclass_fields__.values()}
        kwargs = {k: v for k, v in d.items() if k in known_fields}
        return cls(**kwargs)


@dataclass
class DateStyleConfig:
    font_name: str | None = None  # None = hériter du corps
    bold: bool = False
    italic: bool = False
    alignment: str = "left"  # "left", "center", "right"
    color: str = "#000000"  # Couleur de police hex (default noir)


@dataclass
class DateBoxConfig:
    enabled: bool = False
    padding: float = 2.0
    border_width: float = 0.5
    border_color: str | None = "#000000"
    back_color: str | None = None


@dataclass
class DateLineConfig:
    enabled: bool = False
    width: float = 0.5
    color: str = "#000000"
    gap_after_text_mm: float = 3.0


@dataclass
class StoryConfig:
    """Configuration pour la génération des images Stories."""
    enabled: bool = False
    output_dir: str = "stories"
    width: int = 1080
    height: int = 1920
    cover_font_name: str = "Helvetica-Bold"
    cover_font_size: int = 80
    agenda_font_name: str = "Helvetica"
    agenda_font_size: int = 40
    background_color: str = "#FFFFFF"
    text_color: str = "#000000"
    background_type: str = "color"
    background_image: Optional[str] = None
    background_image_alpha: float = 0.5
    margin: int = 70
    line_spacing_ratio: float = 1.25
    # Zone sûre Instagram : espace réservé en haut (profil) et en bas (réponse)
    safe_top: int = 160
    safe_bottom: int = 200