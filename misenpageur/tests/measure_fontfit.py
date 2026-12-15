# -*- coding: utf-8 -*-
"""Harnais de mesure du calcul de taille de police (pages 1-2). Usage :
    python misenpageur/tests/measure_fontfit.py [--png DIR] fichier.xlsx [...]
Les fichiers sont copiés dans un dossier temporaire (le pipeline exige un préfixe AAAAMM)."""
import os, sys, time, shutil, tempfile, logging, argparse
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)


def run(xlsx, out_dir, forced=None, kv=None):
    from biduleur.csv_utils import parse_bidul
    from biduleur.format_utils import output_html_file
    from misenpageur.misenpageur.html_utils import extract_paragraphs_from_html
    from misenpageur.misenpageur.draw_logic import read_text
    from misenpageur.misenpageur.config import Config
    from misenpageur.misenpageur.layout import Layout
    from misenpageur.misenpageur.pdfbuild import build_pdf
    from misenpageur.misenpageur.layout_builder import build_layout_with_margins
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, os.path.basename(xlsx))
    shutil.copy(xlsx, src)
    body, _agenda, _n = parse_bidul(src)
    html = os.path.join(tmp, "o.html")
    output_html_file(body, original_file_name=src, output_filename=html)
    paras = extract_paragraphs_from_html(read_text(html))
    cfg_path = os.path.join(ROOT, "misenpageur", "config.yml")
    lay_path = os.path.join(ROOT, "misenpageur", "layout.yml")
    cfg = Config.from_yaml(cfg_path)
    cfg.skip_cover = True
    cfg.input_html = html
    cfg.stories["enabled"] = False
    cfg.poster["enabled"] = False  # hors périmètre, et lent
    for k, v in (kv or {}).items():
        setattr(cfg, k, v)
    if forced:
        cfg.font_size_mode, cfg.font_size_forced = "force", forced
    lay = Layout.from_yaml(build_layout_with_margins(lay_path, cfg))
    pdf = os.path.join(out_dir, os.path.splitext(os.path.basename(xlsx))[0] + ".pdf")
    t = time.time()
    rep = build_pdf(ROOT, cfg, lay, pdf, cfg_path, paras)
    return rep, time.time() - t, pdf, len(paras)


def _parse_kv(item):
    """'cle=valeur' -> (cle, valeur typée : bool / int / float / str)."""
    key, _, raw = item.partition("=")
    low = raw.strip().lower()
    if low in ("true", "false"):
        return key, low == "true"
    for conv in (int, float):
        try:
            return key, conv(raw)
        except ValueError:
            pass
    return key, raw


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default=tempfile.mkdtemp())
    ap.add_argument("--forced", type=float)
    ap.add_argument("--set", nargs="*", default=[], help="cle=valeur (ex. font_fit_epsilon=0.1)")
    a = ap.parse_args()
    logging.disable(logging.CRITICAL)
    os.makedirs(a.out, exist_ok=True)
    for f in a.files:
        rep, dt, pdf, n = run(f, a.out, a.forced, dict(_parse_kv(x) for x in a.set))
        sl = rep.get("fit_slack_lines", {})
        print(f"{os.path.basename(f)[:40]:40s} n={n:4d} fs={rep.get('font_size_main'):.3f} "
              f"unused={rep.get('unused_paragraphs')} stretch={rep.get('leading_stretch')} slack_lines="
              + " ".join(f"{k}:{v:.2f}" for k, v in sl.items()) + f" t={dt:.1f}s -> {pdf}")
