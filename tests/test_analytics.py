import json
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.analytics_store import Activity, AnalyticsWriter, PageView, connect, write_view
from app.main import app


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.path = Path(directory) / "analytics.sqlite3"
        self.enterContext(patch.dict(os.environ, EVARA_ANALYTICS_DB=str(self.path)))

    def test_concurrent_batches_and_restart_keep_old_data(self):
        writer = AnalyticsWriter(self.path)
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda n: writer.submit(
                PageView(str(n), "token", n, "/", "browser", True, False, {}, "192.0.2.1")
            ), range(48)))
        writer.close()
        self.assertTrue(all(results))
        AnalyticsWriter(self.path).close()
        with connect(self.path) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM page_views").fetchone()[0], 48)
            self.assertEqual(db.execute("SELECT count(*) FROM client_ips").fetchone()[0], 48)

    def test_activity_can_arrive_before_its_page_from_another_worker(self):
        page_writer = AnalyticsWriter(self.path)
        event_writer = AnalyticsWriter(self.path)
        try:
            event_writer.submit(Activity(
                "event", "view", "token", 2, "content_open", "one", None, "browser", None,
            ))
            page_writer.submit(PageView(
                "view", "token", 1, "/blog", "browser", False, False, {"one": "One"}, None,
            ))
        finally:
            page_writer.close()
            event_writer.close()
        with connect(self.path) as db:
            self.assertEqual(db.execute("SELECT content_id FROM activity").fetchone()[0], "one")

    def test_storage_rolls_back_page_and_ip_together(self):
        with self.assertRaisesRegex(RuntimeError, "rollback"):
            with connect(self.path, initialize=True) as db:
                write_view(db, PageView("test", "token", 1, "/", "browser", True, False, {}, "192.0.2.1"))
                raise RuntimeError("rollback")
        with connect(self.path) as db:
            for table in ("page_views", "client_ips", "confirmed_browsers"):
                self.assertEqual(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)

    def test_counts_only_public_page_responses_and_sets_cookie(self):
        with patch("app.main.ARTICLES_FILE", Path("tests/fixtures/articles/catalog.json")), TestClient(app, base_url="https://example.test", client=("192.0.2.4", 5)) as client:
            home = client.get("/?secret=skip")
            self.assertIn("HttpOnly", home.headers["set-cookie"])
            self.assertIn("Secure", home.headers["set-cookie"])
            self.assertIn("/static/analytics.js", home.text)
            detail = client.get("/articles/" + json.loads(Path("tests/fixtures/articles/catalog.json").read_text("utf-8"))[0]["slug"])
            self.assertEqual(detail.status_code, 200)
            client.get(detail.request.url)
            client.get("/missing")
            client.get("/api/current")
            client.get("/static/analytics.js")
            client.get("/static/blog.html", follow_redirects=False)
            client.get("/blog", headers={"Sec-Purpose": "prefetch;prerender"})
            client.get("/now", headers={"User-Agent": "ExampleBot"})
        with connect(self.path) as db:
            rows = db.execute("SELECT path, is_bot FROM page_views ORDER BY at_ms").fetchall()
            self.assertEqual([row["path"] for row in rows], ["/", detail.request.url.path, detail.request.url.path, "/now"])
            self.assertEqual([row["is_bot"] for row in rows], [0, 0, 0, 1])
            self.assertEqual(db.execute("SELECT count(*) FROM confirmed_browsers").fetchone()[0], 1)

    def test_proxy_boundary(self):
        modified = ProxyHeadersMiddleware(app, trusted_hosts=["192.0.2.2"])
        for peer in ("192.0.2.2", "192.0.2.3"):
            with TestClient(modified, client=(peer, 5)) as client:
                client.get("/", headers={"X-Forwarded-For": "198.51.100.5"})
        with connect(self.path) as db:
            rows = db.execute("SELECT ip FROM client_ips ORDER BY at_ms").fetchall()
            self.assertEqual([row["ip"] for row in rows], ["198.51.100.5", "192.0.2.3"])

    def test_storage_failure_does_not_break_pages(self):
        self.path.mkdir()
        with self.assertLogs("app.analytics_store", level="ERROR"), TestClient(app) as client:
            self.assertEqual(client.get("/").status_code, 200)

    def test_browser_endpoint_accepts_only_validated_associations(self):
        origin = "https://example.test"
        endpoint = "/api/analytics/events"
        media = self.path.parent / "media"
        media.mkdir()
        (media / "records.json").write_text(json.dumps([
            {"title": "示例", "category": "book", "source_url": "https://example.org/book"},
        ]), encoding="utf-8")
        with patch("app.main.MEDIA_DIR", media), TestClient(app, base_url=origin) as client:
            page = client.get("/records/media")
            view, token = re.search(r'data-view="([^"]+)" data-token="([^"]+)"', page.text).groups()
            source_id = re.search(r'data-analytics-source="([^"]+)"', page.text)[1]

            def post(kind, origin=origin, **fields):
                payload = {"id": uuid4().hex, "view_id": view, "token": token, "kind": kind} | fields
                return client.post(endpoint, json=payload, headers={"Origin": origin})

            self.assertEqual(client.get(endpoint).status_code, 405)
            self.assertEqual(post("content_click", "https://elsewhere.test", content_id=source_id).status_code, 403)
            self.assertEqual(post("visible_time", visible_ms=True).status_code, 422)
            self.assertEqual(client.post(endpoint, content=b"x" * 2049, headers={"Origin": origin}).status_code, 413)
            event_id = uuid4().hex
            self.assertEqual(post("content_click", id=event_id, content_id=source_id).status_code, 202)
            post("content_click", id=event_id, content_id=source_id)
            post("content_click", content_id="unlisted")
            post("content_open", content_id=source_id)
            post("content_click", token="a" * 64, content_id=source_id)
            post("content_click", view_id="a" * 32, content_id=source_id)
            post("visible_time", visible_ms=1_000)
            post("visible_time", visible_ms=300)
            post("visible_time", visible_ms=10_000)
        with connect(self.path) as db:
            self.assertEqual(db.execute("SELECT visible_ms FROM page_views").fetchone()[0], 1_000)
            self.assertEqual(db.execute("SELECT count(*) FROM activity").fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT count(*) FROM confirmed_browsers").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
