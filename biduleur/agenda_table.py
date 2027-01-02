"""Agenda HTML « tableau filtrable » pour la page WordPress d'un numéro du Bidul.

Pipeline : fichier tapage (xlsx/csv) -> read_and_sort_file -> événements
normalisés -> enrichissement des lieux via data/lieu.csv (+ lieu_alias.csv) -> fragment HTML
autonome (CSS + JS inline, tout préfixé ``bdl-``) à coller dans un bloc
« HTML personnalisé » de WordPress.
"""
import argparse
import csv
import html
import json
import logging
import re
import unicodedata
from datetime import date
from pathlib import Path

from biduleur.constants import (
    COLONNE_FESTIVALS, COLONNE_INFO, DATE, FESTIVAL, HORAIRE, LIEU, PRIX,
    STYLE_FESTIVAL, VILLE,
)
from biduleur.csv_utils import JOURS_SEMAINE, MOIS_FR, _month_label_from_filename, read_and_sort_file
from biduleur.constants import GENRE_EVT_CONCERT
from biduleur.format_utils import _to_str, capfirst, fmt_prix
from biduleur.markdown_utils import md_to_marks, strip_marks

log = logging.getLogger(__name__)

LIEUX_CSV = Path(__file__).parent / "data" / "lieu.csv"
ALIAS_CSV = Path(__file__).parent / "data" / "lieu_alias.csv"
TYPES = {"c": "Concert", "sv": "Spectacle"}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


# ---------------------------------------------------------------- lieux
def _norm_ville(v: str) -> str:
    """Normalise une ville en dépliant St / Ste (St-Cosme -> Saint-Cosme)."""
    expand = lambda m: "sainte" if m.group(0).lower().startswith("ste") else "saint"
    return _norm(re.sub(r"(?<![a-zA-Z])ste?(?![a-zA-Z])", expand, v or "", flags=re.I))


def _ville_compatible(row_ville: str, ville: str) -> bool:
    """Même ville à l'abréviation / au suffixe près (St-Cosme, Fresnay-sur-Sarthe)."""
    a, b = _norm_ville(row_ville), _norm_ville(ville)
    # lieu.csv porte parfois « Le Mans » par défaut ; sans ville saisie = Le Mans
    return a == b or a.startswith(b) or b.startswith(a) or "lemans" in (a, b)


class LieuIndex:
    """Retrouve une ligne de lieu.csv à partir du lieu/ville saisis dans le tapage.

    Ordre : (nom, ville) exact -> via alias (variante -> nom canonique) avec la
    ville -> nom seul quand il est unique dans lieu.csv (ville saisie absente
    ou différente).
    """

    def __init__(self, rows: list[dict], aliases: dict[str, str]):
        self.by_key: dict[tuple[str, str], dict] = {}
        self.by_name: dict[str, list[dict]] = {}
        for row in rows:
            ville = _norm(row["ville"])
            for nom in {_norm(row["nom"]), _norm(row.get("nom_normalise", ""))} - {""}:
                self.by_key.setdefault((nom, ville), row)
                self.by_name.setdefault(nom, []).append(row)
        self.aliases = aliases

    def find(self, nom: str, ville: str) -> dict | None:
        n, v = _norm(nom), _norm(ville)
        candidates = [n]
        canon = self.aliases.get(n)
        if canon:
            candidates.append(canon)
        for c in candidates:
            if (c, v) in self.by_key:
                return self.by_key[(c, v)]
        for c in candidates:
            rows = self.by_name.get(c, [])
            # noms génériques (« Médiathèque »…) : jamais sans la bonne ville
            if (len({_norm(r["ville"]) for r in rows}) == 1 and not rows[0].get("is_generic")
                    and _ville_compatible(rows[0]["ville"], ville)):
                return rows[0]
        return None


def load_lieux(path: Path = LIEUX_CSV, alias_path: Path | None = ALIAS_CSV) -> LieuIndex:
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    aliases: dict[str, str] = {}
    if alias_path and Path(alias_path).exists():
        with open(alias_path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("variante") and r.get("lieu_nom"):
                    aliases.setdefault(_norm(r["variante"]), _norm(r["lieu_nom"]))
    return LieuIndex(rows, aliases)


def _lieu_info(row: dict | None) -> dict:
    """Extrait ce qui s'affiche sous le nom du lieu."""
    if not row:
        return {}
    voie = " ".join(p for p in (row["adresse_numero"], row["adresse_voie"]) if p)
    info = {"adresse": voie, "code_postal": row["code_postal"] if voie else "",
            "site": row["site"], "facebook": row["facebook"], "instagram": row["instagram"]}
    return {k: v for k, v in info.items() if v}


# ------------------------------------------------------------ événements
def _year_month(path: str) -> tuple[int, int]:
    """Mois/année depuis le nom du fichier : AAAAMM_... ou nom de mois + année."""
    name = Path(path).name
    m = re.match(r"(\d{4})(\d{2})", name)
    if m and 1 <= int(m.group(2)) <= 12:
        return int(m.group(1)), int(m.group(2))
    label = _month_label_from_filename(path)
    y = re.search(r"(20\d{2})", name)
    if label and y:
        num = next(n for n, mois in MOIS_FR.items() if mois.upper() == label)
        return int(y.group(1)), num
    raise ValueError("Impossible de déterminer le mois du fichier : son nom doit commencer par AAAAMM "
                     "(ex. 202601_tapage_biduleur_Janvier_2026.xlsx).")


def _clean_url(v: str) -> str:
    return v.split("|", 1)[0] if "|" in v else v


def build_events(records: list[dict], periods: list[tuple[int, int]], lieux: LieuIndex) -> tuple[list[dict], list[dict]]:
    """Retourne (événements datés, « coups de coeur / en bref »)."""
    events, brefs = [], []
    for rec in records:
        # L'agenda web ignore le balisage markdown (**gras**, *italique*) du tableur.
        # `m` garde les marqueurs pour que [[texte]] survive au upper() ; `g` les retire.
        m = lambda k: md_to_marks(_to_str(rec.get(k, ""))).strip()
        g = lambda k: strip_marks(m(k)).strip()
        titres, types, liens = [], [], []
        for s in rec.get("_spectacle_col_sets", []):
            genre = g(s["genre"]).lower()
            nom, artiste, style = m(s["spectacle"]), m(s["artiste"]), m(s["style"])
            if genre == "img":
                continue
            url = ""
            if "|" in nom:  # lien Excel -> "url|texte"
                url, nom = nom.split("|", 1)
            elif re.match(r"https?://\S+$", nom, re.I) or re.match(r"www\.\S+$", nom, re.I):
                url, nom = nom, ""  # URL seule : c'est un lien, pas un titre
            url = url.strip()
            if url:
                liens.append(url)
            # Casse identique au PDF : concert → ARTISTE en capitales ;
            # sinon (spectacle vivant) 1re lettre en majuscule pour le spectacle et l'artiste.
            if genre == GENRE_EVT_CONCERT:
                artiste = artiste.upper()
            else:
                artiste = capfirst(artiste) if artiste else ""
            titre = f"« {capfirst(nom)} » {artiste}".strip() if nom else artiste
            if titre or style:
                titres.append({"titre": strip_marks(titre or capfirst(style)),
                               "style": strip_marks(style) if titre else "", "url": url})
            if genre in TYPES:
                types.append(TYPES[genre])
        festival = g(FESTIVAL)
        item = {
            "festival": festival if festival.lower() != "nan" else "",
            "festival_style": g(STYLE_FESTIVAL),
            "titres": titres,
            "lien": liens[0] if liens else "",
            "types": sorted(set(types)),
            "heure": g(HORAIRE) if g(HORAIRE).lower() != "inc" else "",
            "lieu": g(LIEU), "ville": g(VILLE) or "Le Mans",  # ville vide = Le Mans
            "prix": "" if g(PRIX).lower() == "nan" else fmt_prix(rec.get(PRIX)),
        }
        day = str(rec.get("Day", ""))
        label = g(DATE)
        if label == COLONNE_INFO or not day.isdigit():
            item["label"] = label
            brefs.append(item)
            continue
        year, month = periods[min(int(rec.get("_source_index") or 0), len(periods) - 1)]
        d = date(year, month, int(day))
        item["date"] = d.isoformat()
        item["jour"] = f"{JOURS_SEMAINE[d.weekday()]} {d.day}"
        item["lieu_info"] = _lieu_info(lieux.find(item["lieu"], item["ville"]))
        events.append(item)
    return events, brefs


# ------------------------------------------------------------- rendu HTML
def _e(s) -> str:
    return html.escape(strip_marks(str(s)), quote=True)


_et = _e  # le markdown du tableur est ignoré dans l'agenda web


def _lieu_cell(ev: dict) -> str:
    out = [f'<div class="bdl-lieu-nom">{_e(ev["lieu"] or ev["ville"])}</div>']
    info = ev["lieu_info"]
    if info.get("adresse"):
        # « 21 Rue du Docteur Leroy, » puis « 72000 Le Mans »
        cp_ville = " ".join(p for p in (info.get("code_postal"), ev["ville"]) if p)
        out.append(f'<div class="bdl-adresse">{_e(info["adresse"])}{"," if cp_ville else ""}'
                   f'{"<br>" + _e(cp_ville) if cp_ville else ""}</div>')
    elif ev["lieu"] and ev["ville"]:
        out.append(f'<div class="bdl-ville">{_e(ev["ville"])}</div>')
    links = [(label, info[k]) for label, k in
             (("Site", "site"), ("Facebook", "facebook"), ("Instagram", "instagram"))
             if info.get(k)]
    if links:
        out.append('<ul class="bdl-liens">' + "".join(
            f'<li><a href="{_e(u)}" target="_blank" rel="noopener">{label}</a></li>' for label, u in links) + "</ul>")
    return "".join(out)


def _event_cell(ev: dict) -> str:
    out = []
    if ev["festival"]:
        sub = f' <span class="bdl-style">({_et(ev["festival_style"])})</span>' if ev["festival_style"] else ""
        out.append(f'<div class="bdl-festival">{_et(ev["festival"])}{sub}</div>')
    for t in ev["titres"]:
        sub = f' <span class="bdl-style">{_et(t["style"])}</span>' if t["style"] else ""
        out.append(f'<div class="bdl-titre">{_et(t["titre"])}{sub}</div>')
    return "".join(out)


def _row(ev: dict) -> str:
    prix = ev["prix"]
    gratuit = prix.strip().lower() in ("0€", "0 €", "gratuit", "entrée libre")
    search = _norm(" ".join([ev["festival"], ev["lieu"], ev["ville"], ev["prix"]]
                            + [t["titre"] + t["style"] for t in ev["titres"]]))
    heure = f'<span class="bdl-heure">{_e(ev["heure"])}</span>' if ev["heure"] else ""
    types = "".join(f'<span class="bdl-badge bdl-badge-{"c" if t == "Concert" else "sv"}">{t}</span>'
                    for t in ev["types"])
    return (
        f'<tr data-date="{ev["date"]}" data-ville="{_e(ev["ville"])}" data-types="{_e(",".join(ev["types"]))}" '
        f'data-gratuit="{int(gratuit)}" data-search="{search}">'
        f'<td data-label="Date"><span class="bdl-jour">{_e(ev["jour"])}</span>{heure}</td>'
        f'<td data-label="Événement">{_event_cell(ev)}</td>'
        f'<td data-label="Lieu">{_lieu_cell(ev)}</td>'
        f'<td data-label="Type">{types}</td>'
        f'<td data-label="Prix" class="bdl-prix">{_e(prix)}</td></tr>'
    )


def _href(url: str) -> str:
    url = _clean_url(url).strip()
    return url if re.match(r"(https?://|mailto:)", url, re.I) else "https://" + url


def _a(text: str, url: str) -> str:
    return (f'<a href="{_e(_href(url))}" target="_blank" rel="noopener">{text}</a>' if url else text)


def _bref(item: dict) -> str:
    if item["festival"]:
        main = _a(f'<strong>{_e(_clean_url(item["festival"]))}</strong>', item.get("lien", ""))
    else:
        main = " + ".join(_a(f'<strong>{_e(t["titre"])}</strong>', t.get("url", "") or item.get("lien", ""))
                          for t in item["titres"])
    sub = f' <span class="bdl-style">{_e(item["festival_style"])}</span>' if item["festival_style"] else ""
    where = ", ".join(p for p in (item["lieu"], item["ville"]) if p)
    return f'<li>{main}{sub}{" — " + _e(where) if where else ""}</li>'


def render_html(events: list[dict], brefs: list[dict], title: str) -> str:
    villes = sorted({e["ville"] for e in events if e["ville"]}, key=_norm)
    n_ville = lambda v: sum(1 for e in events if e["ville"] == v)
    opts = "".join(f'<option value="{_e(v)}">{_e(v)} ({n_ville(v)})</option>' for v in villes)
    jours: dict[str, list] = {}
    for e in events:
        jours.setdefault(e["date"], [e["jour"], 0])[1] += 1
    jours_opts = "".join(f'<option value="{d}">{_e(j)} ({n})</option>' for d, (j, n) in sorted(jours.items()))
    rows = "\n".join(_row(e) for e in events)
    bref_html = ""
    if brefs:
        bref_html = ('<section class="bdl-brefs"><h3>Coups de cœur et en bref</h3><ul>'
                     + "".join(_bref(b) for b in brefs) + "</ul></section>")
    tpl = (Path(__file__).parent / "templates" / "agenda_table.html").read_text(encoding="utf-8")
    return (tpl.replace("{{TITLE}}", _e(title)).replace("{{VILLES}}", opts).replace("{{JOURS}}", jours_opts)
               .replace("{{ROWS}}", rows).replace("{{BREFS}}", bref_html)
               .replace("{{COUNT}}", str(len(events))))


def render_agenda_table(input_file: str, filename_2: str | None = None,
                        lieux_csv: Path = LIEUX_CSV,
                        period: tuple[int, int] | None = None) -> tuple[str, dict]:
    """Fragment HTML prêt à coller dans un bloc « HTML personnalisé » + statistiques.

    filename_2 : 2ᵉ fichier optionnel (Bidul d'été, 2 mois sur une même page).
    period : (année, mois) saisis à la main, prioritaires sur le nom du fichier (1er fichier).
    """
    files = [input_file] + ([filename_2] if filename_2 else [])
    if period:
        periods = [period]
        if filename_2:
            try:
                periods.append(_year_month(filename_2))
            except ValueError:  # 2ᵉ fichier non reconnu : mois suivant
                y, m = period
                periods.append((y + (m == 12), m % 12 + 1))
    else:
        periods = [_year_month(f) for f in files]
    records = read_and_sort_file(input_file, filename_2=filename_2)
    if records is None:
        raise ValueError("Lecture du fichier impossible")
    events, brefs = build_events(records, periods, load_lieux(lieux_csv))
    mois = " – ".join(MOIS_FR[m].capitalize() for _, m in periods)
    title = f"Agenda {mois} {periods[-1][0]}"
    # Pas de ligne vide : l'éditeur WordPress y insérerait des <p>/<br> (wpautop).
    fragment = "\n".join(l for l in render_html(events, brefs, title).splitlines() if l.strip())
    script = fragment[fragment.index("<script>"):]
    if "<" in script[len("<script>"):-len("</script>")]:
        # WordPress prend ce « < » pour une balise et réécrit les « && » suivants en « &#038;&#038; »
        raise ValueError("agenda_table.html : le script ne doit contenir aucun caractère « < » (WordPress le casserait)")
    stats = {"evenements": len(events), "brefs": len(brefs),
             "lieux_enrichis": sum(1 for e in events if e["lieu_info"]),
             "lieux_sans_correspondance": sorted({f'{e["lieu"]} ({e["ville"]})' for e in events if not e["lieu_info"]})}
    log.info("Agenda tableau : %s", json.dumps({k: v for k, v in stats.items() if k != "lieux_sans_correspondance"}))
    return fragment, stats


def generate(input_file: str, output_file: str, filename_2: str | None = None) -> dict:
    fragment, stats = render_agenda_table(input_file, filename_2)
    Path(output_file).write_text(fragment, encoding="utf-8")
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Génère l'agenda HTML en tableau filtrable")
    ap.add_argument("input_file")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO)
    s = generate(a.input_file, a.out)
    print(f"{s['evenements']} événements, {s['lieux_enrichis']} avec lieu enrichi, {s['brefs']} en bref")
    print("Sans correspondance :", *s["lieux_sans_correspondance"], sep="\n  ")
