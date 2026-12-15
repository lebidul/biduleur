"""Tests de publisher.wordpress_article avec un faux serveur WordPress local."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from PIL import Image

from publisher import wordpress as wp
from publisher import wordpress_article as art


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

    def do_GET(self):
        self.state["get"] = self.path
        self._send(200, self.state["existing"])

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path.startswith("/wp-json/wp/v2/media"):
            n = len(self.state["media"]) + 1
            self.state["media"].append((self.headers["Content-Disposition"], self.headers["Content-Type"], raw))
            self._send(201, {"id": 100 + n, "source_url": f"https://x/wp-content/uploads/f{n}"})
        else:
            self.state["post"] = (self.path, json.loads(raw))
            self._send(201, {"id": 7, "status": "draft", "link": "https://x/?p=7", "modified": "m"})


@pytest.fixture
def server(tmp_path):
    _Handler.state = {"existing": [], "media": []}
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    cover = tmp_path / "c.png"
    Image.new("RGB", (3000, 4000), "red").save(cover)
    yield _Handler.state, wp.WordPressConfig(f"http://127.0.0.1:{srv.server_port}", "u", "p", 5), str(pdf), str(cover)
    srv.shutdown()


def test_names():
    assert art.pdf_upload_name(2026, 12, 319) == "2026-12 Bidul-319.pdf"
    assert art.article_title(2026, 12, 319) == "Le Bidul de décembre 2026 #319"
    assert art.article_slug(2026, 8, 320) == "le-bidul-de-aout-2026-320"


def test_creates_draft_with_media(server):
    state, cfg, pdf, cover = server
    res = art.create_bidul_draft(cfg, 2026, 12, 319, pdf, cover)
    path, body = state["post"]
    assert path == "/wp-json/wp/v2/posts" and body["status"] == "draft"
    assert body["slug"] == "le-bidul-de-decembre-2026-319" and body["title"] == "Le Bidul de décembre 2026 #319"
    assert '"id":101' in body["content"] and 'wp-image-102' in body["content"]
    pdf_ct, pdf_raw = state["media"][0][1], state["media"][0][2]
    assert pdf_ct.startswith("multipart/form-data; boundary=")
    assert b'name="file"; filename="2026-12 Bidul-319.pdf"' in pdf_raw and b"Content-Type: application/pdf" in pdf_raw
    img_raw = state["media"][1][2]
    assert b"Content-Type: image/jpeg" in img_raw and b"\xff\xd8" in img_raw
    assert res.link == "https://x/?p=7"


def test_updates_existing_draft_and_refuses_published(server):
    state, cfg, pdf, cover = server
    state["existing"] = [{"id": 42, "status": "draft"}]
    art.create_bidul_draft(cfg, 2026, 12, 319, pdf, cover)
    assert state["post"][0] == "/wp-json/wp/v2/posts/42"
    state["existing"] = [{"id": 42, "status": "publish"}]
    with pytest.raises(wp.WordPressError):
        art.create_bidul_draft(cfg, 2026, 12, 319, pdf, cover)


def test_missing_files(server):
    _, cfg, pdf, _ = server
    with pytest.raises(wp.WordPressError):
        art.create_bidul_draft(cfg, 2026, 12, 319, pdf, "/nope.png")
