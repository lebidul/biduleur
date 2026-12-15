from leTruc.web import settings
from leTruc.web.app import Api


def test_theme_par_defaut_et_persistance(tmp_path, monkeypatch):
    monkeypatch.setenv("LETRUC_SETTINGS_DIR", str(tmp_path))
    assert settings.load_theme() == "dark"
    settings.save_theme("light")
    assert settings.load_theme() == "light"
    settings.save_theme("bizarre")  # valeur invalide ignorée
    assert settings.load_theme() == "light"


def test_get_state(tmp_path, monkeypatch):
    monkeypatch.setenv("LETRUC_SETTINGS_DIR", str(tmp_path))
    st = Api().get_state()
    assert {"version", "schema", "groups", "defaults", "theme", "fonts", "abbreviations"} <= set(st)
    assert st["theme"] == "dark"
    assert st["defaults"]["print_pdf"] is True
    assert isinstance(st["fonts"], list) and st["fonts"]


def test_check_input_fichier_absent(tmp_path):
    r = Api().check_input(str(tmp_path / "nope.xlsx"))
    assert r["ok"] is False and r["message"]


def test_derive_paths(tmp_path):
    r = Api().derive_paths(str(tmp_path / "m.xlsx"))
    assert r["out_pdf"].endswith("m.pdf")


def test_get_image_preview(tmp_path):
    from PIL import Image
    p = tmp_path / "a.png"
    Image.new("RGB", (400, 300), "red").save(p)
    url = Api().get_image_preview(str(p), 100)
    assert url.startswith("data:image/png;base64,")
    assert Api().get_image_preview(str(tmp_path / "absent.png")) == ""


def test_get_image_preview_shrinks(tmp_path):
    import base64
    import io
    from PIL import Image
    p = tmp_path / "b.png"
    Image.new("RGB", (400, 300), "blue").save(p)
    url = Api().get_image_preview(str(p), 100)
    im = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))
    assert max(im.size) <= 100


import threading

from leTruc.web import schema, service


def test_start_run_erreurs_de_champ(tmp_path):
    p = schema.build_defaults({})
    r = Api().start_run(p)  # pas de fichier d'entrée ni de titre
    assert r["ok"] is False and "input_file" in r["errors"] and "poster_title" in r["errors"]


def test_start_run_lance_et_notifie(tmp_path, monkeypatch):
    f = tmp_path / "m.xlsx"
    f.write_text("x")
    sent, done = [], threading.Event()
    from leTruc.web import app as appmod
    def fake_js(call, *a):
        sent.append((call, a))
        if call == "onDone":
            done.set()

    monkeypatch.setattr(appmod, "_js", fake_js)

    def runner(q, stop_event=None, **kw):
        q.put(("start", 2)); q.put(("status", "Étape 1/2", 1, None)); q.put(("final", True, "Terminé"))

    api = Api()
    api._run = service.RunManager(runner=runner)
    p = schema.build_defaults({})
    p.update({"input_file": str(f), "poster_title": "T"})
    assert api.start_run(p) == {"ok": True}
    assert done.wait(5)
    assert [c for c, _ in sent] == ["onProgress", "onProgress", "onDone"]
    assert sent[-1][1][0] is True


def test_start_run_deja_en_cours(tmp_path, monkeypatch):
    from leTruc.web import app as appmod
    done = threading.Event()
    monkeypatch.setattr(appmod, "_js", lambda call, *a: done.set() if call == "onDone" else None)
    f = tmp_path / "m.xlsx"
    f.write_text("x")
    started = threading.Event()

    def runner(q, stop_event=None, **kw):
        q.put(("start", 1))
        started.set()
        stop_event.wait(5)
        q.put(("final", False, "Traitement interrompu"))

    api = Api()
    api._run = service.RunManager(runner=runner)
    p = schema.build_defaults({})
    p.update({"input_file": str(f), "poster_title": "T"})
    assert api.start_run(p) == {"ok": True}
    assert started.wait(5)
    r = api.start_run(p)
    assert r["ok"] is False and r["error"]
    assert api._run.running is True
    api.stop_run()
    assert done.wait(5)
    assert not api._run.running


def test_start_run_echec_lisible(tmp_path, monkeypatch):
    from leTruc.web import app as appmod
    f = tmp_path / "m.xlsx"
    f.write_text("x")
    sent, done = [], threading.Event()

    def fake_js(call, *a):
        sent.append((call, a))
        if call == "onDone":
            done.set()

    monkeypatch.setattr(appmod, "_js", fake_js)
    msg = "Colonnes manquantes dans le fichier :\n\n• DATE"

    def runner(q, stop_event=None, **kw):
        q.put(("final", False, msg))

    api = Api()
    api._run = service.RunManager(runner=runner)
    p = schema.build_defaults({})
    p.update({"input_file": str(f), "poster_title": "T"})
    assert api.start_run(p) == {"ok": True}
    assert done.wait(5)
    assert sent[-1] == ("onDone", (False, msg, [], msg, ""))


def test_export_config_via_api(tmp_path, monkeypatch):
    from leTruc.web import app as appmod
    dest = tmp_path / "out.json"

    class FakeWin:
        def create_file_dialog(self, *a, **k):
            return str(dest)

    monkeypatch.setattr(appmod, "_window", lambda: FakeWin())
    p = schema.build_defaults({})
    p.update({"poster_title": "T"})
    r = Api().export_config(p)
    assert r == {"ok": True, "path": str(dest)} and dest.exists()


def test_import_config_via_api(tmp_path, monkeypatch):
    import json
    from leTruc.web import app as appmod
    src = tmp_path / "in.json"
    src.write_text(json.dumps({"auteur_couv": "Zoé"}), encoding="utf-8")

    class FakeWin:
        def create_file_dialog(self, *a, **k):
            return [str(src)]

    monkeypatch.setattr(appmod, "_window", lambda: FakeWin())
    assert Api().import_config() == {"values": {"auteur_couv": "Zoé"}}


def test_wordpress_state_sans_mot_de_passe(monkeypatch):
    from publisher import wordpress as wp
    monkeypatch.setattr(wp, "load_config", lambda *a, **k: wp.WordPressConfig(
        "https://exemple.fr", "bob", "secret-pw", 7))
    st = Api().get_wordpress_state()
    assert st["user"] == "bob" and st["password_saved"] is True
    assert "secret-pw" not in repr(st) and st["page_url"].endswith("post=7")


def test_suggest_article_url_convention():
    page = "https://exemple.fr/wp-admin/post.php?post=42&action=edit"
    u = Api().suggest_article_url(page, "319", "202602_tapage_biduleur_Fevrier_2026.xlsx")
    assert u.startswith("https://exemple.fr/") and "319" in u


def test_get_logo_data_url():
    from leTruc.web.app import Api
    assert Api().get_logo(64).startswith("data:image/png;base64,")


def test_start_run_en_echec_ne_memorise_rien(tmp_path, monkeypatch):
    f = tmp_path / "m.xlsx"
    f.write_text("x")
    saved = []
    monkeypatch.setattr(service, "remember_wordpress", lambda kw: saved.append(kw))

    class Busy:
        running = False

        def start(self, kwargs, on_event):
            raise RuntimeError("Une création est déjà en cours.")

    api = Api()
    api._run = Busy()
    p = schema.build_defaults({})
    p.update({"input_file": str(f), "poster_title": "T"})
    r = api.start_run(p)
    assert r == {"ok": False, "error": "Une création est déjà en cours."}
    assert saved == [] and api._last_kwargs == {}
