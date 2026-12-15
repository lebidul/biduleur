"""Tests de publisher.wordpress_anciens / wordpress_issue avec un faux serveur WordPress local."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from PIL import Image

from publisher import wordpress as wp
from publisher import wordpress_anciens as anc
from publisher.wordpress_article import IssueMedia
from publisher.wordpress_issue import publish_issue

GALLERY = ('<p>Intro</p>\n\n<!-- wp:gallery {"ids":[1,2],"columns":4} -->\n'
           '<figure class="wp-block-gallery"><!-- wp:image {"id":2} -->\n<figure class="wp-block-image">'
           '<img src="a" class="wp-image-2"/></figure>\n<!-- /wp:image --></figure>\n<!-- /wp:gallery -->\n\n'
           '<!-- wp:paragraph -->\n<p></p>\n<!-- /wp:paragraph -->')
MEDIA = IssueMedia(10, "https://x/f.pdf", 11, "https://x/f.jpg")


def test_insert_issue_appends_inside_gallery_and_ids():
    out = anc.insert_issue(GALLERY, 312, 11, "https://x/f.jpg", "https://x/f.pdf")
    assert '"ids":[1,2,11]' in out and anc.has_issue(out, 312) and not anc.has_issue(out, 31)
    assert out.index("bidul-312") < out.index("<!-- /wp:gallery -->")
    assert out.startswith("<p>Intro</p>") and out.endswith("<!-- /wp:paragraph -->")
    assert "Lire le PDF" in out and 'href="https://x/f.pdf"' in out


def test_insert_issue_needs_gallery():
    with pytest.raises(wp.WordPressError):
        anc.insert_issue("<p>rien</p>", 312, 1, "u", "p")


def test_parse_page_ref():
    assert anc.parse_page_ref("https://www.lebidul.com/les-anciens-numeros/") == (
        "https://www.lebidul.com", None, "les-anciens-numeros")
    assert anc.parse_page_ref("https://x/wp-admin/post.php?post=9&action=edit") == ("https://x", 9, None)
    for bad in ("", "https://x/", "https://x/wp-admin/post.php"):
        with pytest.raises(wp.WordPressError):
            anc.parse_page_ref(bad)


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
        if "/posts" in self.path:
            self._send(200, [])
        elif "slug=" in self.path:
            self._send(200, [{"id": 77}])
        else:
            self._send(200, {"id": 77, "content": {"raw": self.state["raw"]}})

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        if "/media" in self.path:
            self.state["uploads"] = self.state.get("uploads", 0) + 1
            n = self.state["uploads"]
            self._send(201, {"id": 100 + n, "source_url": f"https://x/u{n}"})
        elif "/posts" in self.path:
            self._send(201, {"id": 5, "status": "draft", "link": "https://x/?p=5"})
        else:
            self.state["page"] = (self.path, json.loads(raw))
            self._send(200, {"id": 77, "status": "publish", "link": "https://x/anciens/"})


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.setattr(anc, "BACKUP_DIR", tmp_path / "bk")
    _Handler.state = {"raw": GALLERY}
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF")
    cover = tmp_path / "c.png"
    Image.new("RGB", (50, 80), "red").save(cover)
    site = f"http://127.0.0.1:{srv.server_port}"
    yield _Handler.state, wp.WordPressConfig(site, "u", "p", 5), site, str(pdf), str(cover), tmp_path
    srv.shutdown()


def test_add_issue_by_slug_backup_and_skip_duplicate(server):
    state, cfg, site, *_rest, tmp = server
    res = anc.add_issue(cfg, f"{site}/les-anciens-numeros/", "draft", 312, lambda: MEDIA)
    path, body = state["page"]
    assert path == "/wp-json/wp/v2/pages/77" and body["status"] == "draft"
    assert anc.has_issue(body["content"], 312) and res.link == "https://x/anciens/"
    assert len(list((tmp / "bk").glob("page-77-*.html"))) == 1
    state["raw"] = body["content"]
    assert anc.add_issue(cfg, f"{site}/les-anciens-numeros/", "publish", 312, lambda: 1 / 0) is None


def test_publish_issue_uploads_once_for_both_steps(server):
    state, cfg, site, pdf, cover, _ = server
    lines = publish_issue(cfg, 2026, 12, 319, pdf, cover, True,
                          {"url": f"{site}/les-anciens-numeros/", "status": "publish"})
    assert state["uploads"] == 2  # PDF + couverture, une seule fois pour les deux étapes
    assert any("article en brouillon" in l for l in lines) and any("anciens numéros (publish)" in l for l in lines)
