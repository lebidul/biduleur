import threading
import time

import pytest

from leTruc.web import schema, service


def _payload(tmp_path, **over):
    f = tmp_path / "mois.xlsx"
    f.write_text("x")
    p = schema.build_defaults({})
    p.update({"input_file": str(f), "poster_title": "Mon agenda"})
    p.update(over)
    return p


def test_derive_paths(tmp_path):
    d = service.derive_paths(str(tmp_path / "mois.xlsx"))
    assert d["out_pdf"] == str(tmp_path / "mois.pdf")
    assert d["out_svg_dir"] == str(tmp_path / "svgs")
    assert d["stories_output_dir"] == str(tmp_path / "stories")


def test_payload_valide(tmp_path):
    kwargs, errors = service.build_pipeline_kwargs(_payload(tmp_path))
    assert errors == {}
    assert kwargs["out_pdf"] == str(tmp_path / "mois.pdf")
    assert isinstance(kwargs["page_margin_mm"], float)
    assert isinstance(kwargs["stories_font_size"], int)
    assert "status_queue" not in kwargs and "stop_event" not in kwargs


def test_virgule_decimale(tmp_path):
    kwargs, errors = service.build_pipeline_kwargs(_payload(tmp_path, page_margin_mm="1,5"))
    assert errors == {}
    assert kwargs["page_margin_mm"] == 1.5


def test_nombre_invalide_signale_le_champ(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, date_spacing="abc"))
    assert "date_spacing" in errors


def test_champs_obligatoires(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, poster_title="  ", input_file=""))
    assert "poster_title" in errors and "input_file" in errors


def test_fichier_inexistant(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, input_file=str(tmp_path / "absent.xlsx")))
    assert "input_file" in errors


def test_mode_ete_exige_le_second_fichier(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, summer_mode=True, input_file_2=""))
    assert "input_file_2" in errors


def test_chemin_de_sortie_personnalise_conserve(tmp_path):
    kwargs, _ = service.build_pipeline_kwargs(_payload(tmp_path, out_pdf=str(tmp_path / "x" / "mon.pdf")))
    assert kwargs["out_pdf"] == str(tmp_path / "x" / "mon.pdf")


def test_abbreviations_transmises(tmp_path):
    kwargs, _ = service.build_pipeline_kwargs(_payload(tmp_path, abbreviations_enabled={"saint": True}))
    assert kwargs["abbreviations_enabled"] == {"saint": True}


def test_cles_inconnues_ignorees(tmp_path):
    kwargs, _ = service.build_pipeline_kwargs(_payload(tmp_path, wordpress={"publish": True}, n_importe_quoi=1))
    assert "n_importe_quoi" not in kwargs and "wordpress" not in kwargs


def test_list_outputs(tmp_path):
    pdf = tmp_path / "a.pdf"
    pdf.write_text("x")
    out = service.list_outputs({"out_pdf": str(pdf), "generate_svg": True,
                                "out_svg_dir": str(tmp_path / "absent")})
    assert out == [{"label": "PDF", "path": str(pdf), "kind": "file"}]


def test_run_manager_relaie_les_messages():
    def runner(q, stop_event=None, **kw):
        q.put(("start", 3))
        q.put(("status", "Étape 1", 1, None))
        q.put(("final", True, "Terminé"))

    events, done = [], threading.Event()

    def on_event(ev):
        events.append(ev)
        if ev["type"] == "final":
            done.set()

    mgr = service.RunManager(runner=runner)
    mgr.start({"a": 1}, on_event)
    assert done.wait(5)
    assert [e["type"] for e in events] == ["start", "status", "final"]
    assert events[1] == {"type": "status", "text": "Étape 1", "step": 1}
    assert events[2] == {"type": "final", "ok": True, "message": "Terminé"}


def test_run_manager_exception_du_runner():
    def runner(q, stop_event=None, **kw):
        raise RuntimeError("boum")

    events, done = [], threading.Event()
    mgr = service.RunManager(runner=runner)
    mgr.start({}, lambda ev: (events.append(ev), ev["type"] == "final" and done.set()))
    assert done.wait(5)
    assert events[-1]["ok"] is False and "boum" in events[-1]["message"]


def test_run_manager_stop_leve_l_evenement():
    seen = {}

    def runner(q, stop_event=None, **kw):
        stop_event.wait(5)
        seen["stopped"] = stop_event.is_set()
        q.put(("final", False, "Traitement interrompu"))

    done = threading.Event()
    mgr = service.RunManager(runner=runner)
    mgr.start({}, lambda ev: ev["type"] == "final" and done.set())
    mgr.stop()
    assert done.wait(5) and seen["stopped"]
    assert mgr.running is False


def test_wordpress_incoherent_signale_une_erreur(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, wordpress={
        "publish": True, "page_url": "pas une url", "user": "", "password": ""}))
    assert "wordpress" in errors


def test_wordpress_decoche_n_ajoute_rien(tmp_path):
    kwargs, errors = service.build_pipeline_kwargs(_payload(tmp_path, wordpress={"publish": False}))
    assert errors == {} and "wordpress_publish" not in kwargs


def test_copy_template_produit_un_fichier(tmp_path):
    for kind in ("csv", "xlsx"):
        dest = tmp_path / f"m.{kind}"
        service.copy_template(kind, str(dest))
        assert dest.stat().st_size > 0


def test_cases_impression_et_svg(tmp_path):
    k, e = service.build_pipeline_kwargs(_payload(tmp_path, print_pdf=True, svg_pdf=False))
    assert e == {} and k["generate_svg"] is True and k["svg_for_pdf"] is False and "svg_pdf" not in k
    k, _ = service.build_pipeline_kwargs(_payload(tmp_path, print_pdf=False, svg_pdf=False))
    assert k["generate_svg"] is False
    k, _ = service.build_pipeline_kwargs(_payload(tmp_path, print_pdf=False, svg_pdf=True))
    assert k["generate_svg"] is True and k["svg_for_pdf"] is True


def test_kwargs_acceptes_par_run_pipeline(tmp_path):
    import inspect

    from leTruc._helpers import run_pipeline
    k, _ = service.build_pipeline_kwargs(_payload(tmp_path))
    assert set(k) - set(inspect.signature(run_pipeline).parameters) == set()


def test_wordpress_non_memorise_si_erreur(tmp_path, monkeypatch):
    from leTruc.web import wordpress_ui
    saved = []
    monkeypatch.setattr(wordpress_ui, "remember", lambda cfg: saved.append(cfg))
    service.build_pipeline_kwargs(_payload(tmp_path, wordpress={"publish": True, "page_url": "https://x.fr/wp-admin/post.php?post=1&action=edit", "user": "u", "password": "p"}))
    assert saved == []


def test_run_manager_demarrage_concurrent_refuse():
    gate, started = threading.Event(), threading.Event()

    def runner(q, stop_event=None, **kw):
        started.set()
        gate.wait(5)
        q.put(("final", True, "ok"))

    mgr = service.RunManager(runner=runner)
    done = threading.Event()
    mgr.start({}, lambda ev: ev["type"] == "final" and done.set())
    with pytest.raises(RuntimeError, match="déjà en cours"):
        mgr.start({}, lambda ev: None)
    gate.set()
    assert done.wait(5)


def test_run_manager_sans_final_en_emet_un():
    events, done = [], threading.Event()
    mgr = service.RunManager(runner=lambda q, stop_event=None, **kw: None)
    mgr.start({}, lambda ev: (events.append(ev), ev["type"] == "final" and done.set()))
    assert done.wait(5)
    assert events[-1]["ok"] is False and events[-1]["message"]
    assert mgr.running is False


def test_run_manager_systemexit_du_runner_est_rapporte():
    def runner(q, stop_event=None, **kw):
        raise SystemExit(2)
    events, done = [], threading.Event()
    mgr = service.RunManager(runner=runner)
    mgr.start({}, lambda ev: (events.append(ev), ev["type"] == "final" and done.set()))
    assert done.wait(5)
    assert events[-1]["ok"] is False and "SystemExit" in events[-1]["message"]
    assert mgr.running is False


def test_run_manager_elague_les_threads_termines():
    mgr = service.RunManager(runner=lambda q, stop_event=None, **kw: q.put(("final", True, "ok")))
    for _ in range(3):
        done = threading.Event()
        mgr.start({}, lambda ev: ev["type"] == "final" and done.set())
        assert done.wait(5)
        time.sleep(0.1)
    assert len(mgr._threads) <= 4
