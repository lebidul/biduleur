"""Tests de publisher.wordpress avec un faux serveur WordPress local."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from publisher import wordpress as wp

FRAGMENT = "<style>a{}</style><div>agenda</div><script>var x = 1 && 2;</script>"


class _Handler(BaseHTTPRequestHandler):
    state: dict = {}

    def log_message(self, *a):
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _check(self):
        if self.headers.get("Authorization") != self.state["auth"]:
            self._send(401, {"code": "incorrect_password", "message": "Non"})
            return False
        if not self.path.startswith("/wp-json/wp/v2/pages/5"):
            self._send(404, {"code": "rest_post_invalid_id", "message": "ID invalide"})
            return False
        return True

    def do_GET(self):
        if self._check():
            self._send(200, {"content": {"raw": self.state["raw"]}})

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))  # lire avant de répondre (sinon reset)
        if not self._check():
            return
        body = json.loads(raw)
        self.state["posted"] = body
        saved = body["content"]
        if self.state.get("strip"):
            saved = saved.replace("<script>var x = 1 && 2;</script>", "")
        self._send(200, {"id": 5, "status": body["status"], "link": "https://x/agenda",
                         "modified": "2026-01-01T00:00:00", "content": {"raw": saved}})


@pytest.fixture
def server():
    _Handler.state = {"auth": "Basic " + __import__("base64").b64encode(b"u:p p").decode(), "raw": ""}
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield _Handler.state, wp.WordPressConfig(f"http://127.0.0.1:{srv.server_port}", "u", "p p", 5)
    srv.shutdown()


def test_publish_wraps_block_and_defaults_to_draft(server):
    state, cfg = server
    res = wp.publish_agenda(FRAGMENT, cfg)
    assert state["posted"]["status"] == "draft"
    assert state["posted"]["content"] == f"<!-- wp:html -->\n{FRAGMENT}\n<!-- /wp:html -->"
    assert res.page_id == 5 and res.link == "https://x/agenda"


def test_markers_keep_rest_of_page(server):
    state, cfg = server
    state["raw"] = f"avant {wp.MARKER_START}vieux{wp.MARKER_END} après"
    wp.publish_agenda(FRAGMENT, cfg, status="publish", use_markers=True)
    c = state["posted"]["content"]
    assert c.startswith("avant ") and c.endswith(" après") and "vieux" not in c and FRAGMENT in c
    assert state["posted"]["status"] == "publish"


def test_markers_missing(server):
    state, cfg = server
    state["raw"] = "rien"
    with pytest.raises(wp.WordPressError) as e:
        wp.publish_agenda(FRAGMENT, cfg, use_markers=True)
    assert e.value.kind == "config"


def test_filtered_content_detected(server):
    state, cfg = server
    state["strip"] = True
    with pytest.raises(wp.WordPressError) as e:
        wp.publish_agenda(FRAGMENT, cfg)
    assert e.value.kind == "filtered"


def test_bad_password_and_bad_page(server):
    _, cfg = server
    cfg.app_password = "mauvais"
    with pytest.raises(wp.WordPressError) as e:
        wp.publish_agenda(FRAGMENT, cfg)
    assert e.value.kind == "auth"
    cfg.app_password, cfg.page_id = "p p", 99
    with pytest.raises(wp.WordPressError) as e:
        wp.publish_agenda(FRAGMENT, cfg)
    assert e.value.kind == "not_found"


def test_network_error():
    cfg = wp.WordPressConfig("http://127.0.0.1:1", "u", "p", 5)
    with pytest.raises(wp.WordPressError) as e:
        wp.publish_agenda(FRAGMENT, cfg)
    assert e.value.kind == "network"


def test_config_validation_and_roundtrip(tmp_path):
    with pytest.raises(wp.WordPressError):
        wp.WordPressConfig("https://x", "", "", 0).validate()
    f = tmp_path / "c.json"
    cfg = wp.WordPressConfig("https://x", "u", "pw", 5)
    wp.save_config(cfg, f)
    assert wp.load_config(f) == cfg
    assert wp.load_config(tmp_path / "absent.json") == wp.WordPressConfig()


def test_parse_page_url():
    assert wp.parse_page_url("https://www.lebidul.com/wp-admin/post.php?post=5&action=edit") == (
        "https://www.lebidul.com", 5)
    assert wp.page_edit_url("https://x/", 7) == "https://x/wp-admin/post.php?post=7"
    for bad in ("", "lebidul.com", "https://x/wp-admin/post.php", "https://x/?post=abc"):
        with pytest.raises(wp.WordPressError):
            wp.parse_page_url(bad)
