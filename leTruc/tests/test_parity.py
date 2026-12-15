# leTruc/tests/test_parity.py
import re
from pathlib import Path

from leTruc.web import schema

APP = Path(__file__).resolve().parents[1] / "app.py"

# variables Tk de l'ancienne interface sans équivalent direct (dérivées, internes ou remplacées)
_IGNORED = {"result_queue", "status_var", "wp_publish_var", "wp_url_var", "wp_user_var", "wp_password_var",
            "wp_status_var", "wp_number_var", "wp_article_var", "wp_article_url_var", "wp_anciens_var",
            "wp_anciens_url_var", "wp_anciens_status_var"}
_RENAMED = {"input_var": "input_file", "input2_var": "input_file_2", "pdf_var": "out_pdf", "html_var": "out_html",
            "agenda_var": "out_agenda_html", "svg_output_var": "out_svg_dir",
            "stories_output_var": "stories_output_dir", "cover_var": "cover_image",
            "auteur_var": "auteur_couv", "auteur_url_var": "auteur_couv_url", "ours_png_var": "ours_background_png",
            "ours_svg_var": "ours_svg_file", "logos_var": "logos_dir", "logos_padding_var": "logos_padding_mm",
            "logos_svg_var": "logos_svg_file", "logos_print_svg_var": "logos_print_svg_file",
            "margin_var": "page_margin_mm", "date_separator_var": "date_separator_type",
            "date_align_var": "date_alignment", "alpha_var": "background_alpha",
            "safety_factor_var": "font_size_safety_factor", "cucaracha_font_var": "cucaracha_text_font",
            "cucaracha_value_var": "cucaracha_value", "chapeau_icon_var": "chapeau_icon_enabled",
            "free_icon_var": "free_icon_enabled", "font_size_forced_var": "font_size_forced",
            "font_size_mode_var": "font_size_mode", "poster_design_var": "poster_design",
            "stories_alpha_var": "stories_alpha", "summer_separator_style_var": "summer_separator_style",
            # variable Tk jamais lue ailleurs ; le réglage réel est ours_layout
            "ours_type_var": "ours_layout"}


def test_chaque_variable_tk_a_un_champ_du_schema():
    names = set(re.findall(r"self\.(\w+_var)\b\s*=\s*tk\.", APP.read_text(encoding="utf-8")))
    keys = {f.key for f in schema.FIELDS}
    missing = []
    for n in sorted(names - _IGNORED):
        key = _RENAMED.get(n, n[:-4])  # "xxx_var" → "xxx"
        if key not in keys:
            missing.append(f"{n} → {key}")
    assert missing == [], "réglages Tk sans équivalent dans le schéma : " + ", ".join(missing)
