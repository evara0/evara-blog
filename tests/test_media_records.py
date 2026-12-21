from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.media_records import load_media_records


class MediaRecordsTests(unittest.TestCase):
    def setUp(self):
        stack = self.enterContext(ExitStack())
        self.root = Path(stack.enter_context(TemporaryDirectory()))
        self.media = self.root / "media"
        self.covers = self.media / "covers"
        self.covers.mkdir(parents=True)
        self.catalog = self.media / "records.json"
        stack.enter_context(patch("app.main.MEDIA_DIR", self.media))
        self.client = stack.enter_context(TestClient(app))

    def save(self, data):
        self.catalog.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_white_tree_and_records_are_server_rendered_without_javascript(self):
        self.save([{"title": "林中札记", "category": "book", "source_url": "https://example.com/"}])
        page = self.client.get("/records/media").text
        self.assertIn('class="media-strip"', page)
        self.assertIn("<h3>林中札记</h3>", page)
        self.assertIn('href="https://example.com/" data-analytics-source=', page)
        self.assertEqual(page.count('id="er-silhouette"'), 1)
        self.assertIn('<use href="#er-silhouette" fill=', page)
        self.assertIn('<script src="/static/media/roost.js" defer>', page)
        self.assertIn('href="/static/media/roost.css"', page)
        for path in ("/static/media/roost.js", "/static/media/roost.css"):
            self.assertEqual(self.client.get(path).status_code, 200)

    def test_empty_missing_and_invalid_catalog_states(self):
        for data in (None, []):
            with self.subTest(data=data):
                if data is not None:
                    self.save(data)
                self.assertEqual(load_media_records(self.media), [])
                response = self.client.get("/records/media")
                self.assertEqual(response.status_code, 200)
                self.assertIn("还没有书影音记录，之后会在这里分享。", response.text)

        for data in ({}, ["invalid"], [{"title": " ", "category": "book"}],
                     [{"title": "作品", "category": ["book"]}], [{"title": "作品", "category": "other"}]):
            with self.subTest(data=data), self.assertLogs("app.media_records", level="WARNING"):
                self.save(data)
                self.assertIsNone(load_media_records(self.media))

        for content in (b'{"PRIVATE_MARKER":', b"\xff"):
            with self.subTest(content=content), self.assertLogs("app.media_records", level="WARNING"):
                self.catalog.write_bytes(content)
                response = self.client.get("/records/media")
                self.assertEqual(response.status_code, 200)
                self.assertIn("暂时无法读取书影音记录", response.text)
                self.assertIn('aria-current="page">书影音', response.text)
                self.assertNotIn("PRIVATE_MARKER", response.text)

        with patch("pathlib.Path.read_text", side_effect=PermissionError), self.assertLogs("app.media_records", level="WARNING"):
            self.assertIsNone(load_media_records(self.media))

    def test_order_optional_fields_reload_and_plain_text(self):
        self.save([
            {"title": "  纸上的风 <script> ", "category": "book", "date": "2024-02-29", "rating": 0,
             "comment": '<img src="/private"> & 内容', "source_url": "https://example.com/?a=1&b=2"},
            {"title": "虚构电影", "category": "film-tv", "date": "2025-02-29", "rating": True,
             "cover": "missing.png", "comment": 7, "source_url": "javascript:alert(1)"},
            {"title": "无题手记", "category": "music"},
        ])
        with patch("app.main.read_signature", return_value="测试签名"), self.assertLogs("app.media_records", level="WARNING"):
            response = self.client.get("/records/media")
        page = response.text
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertLess(page.index("纸上的风"), page.index("虚构电影"))
        self.assertLess(page.index("虚构电影"), page.index("无题手记"))
        date_position = page.index('datetime="2024-02-29"')
        self.assertLess(page.index('class="media-comment"'), date_position)
        self.assertLess(date_position, page.index('href="https://example.com/?a=1&amp;b=2"'))
        for value in ("书籍", "电影", "专辑", "2024-02-29", "0 / 10", "测试签名", "纸上的风 &lt;script&gt;",
                      '&lt;img src=&#34;/private&#34;&gt; &amp; 内容', 'href="https://example.com/?a=1&amp;b=2"'):
            self.assertIn(value, page)
        for value in ("<script>", "/records/media/covers/", "2025-02-29", "True / 10", "javascript:"):
            self.assertNotIn(value, page)
        self.assertNotIn("<img", page[page.index('<section class="media-shelf">'):])
        self.assertIn('href="/records/media"', self.client.get("/records").text)
        legacy = self.client.get("/static/record-media.html", follow_redirects=False)
        self.assertEqual((legacy.status_code, legacy.headers["location"]), (307, "/records/media"))

        self.save([{"title": "更新后的作品", "category": "music"}])
        updated = self.client.get("/records/media").text
        self.assertIn("更新后的作品", updated)
        self.assertNotIn("纸上的风", updated)

    def test_source_link_labels_use_the_actual_hostname(self):
        for url, label in (
            ("https://bangumi.tv/subject/389156", "Bangumi"),
            ("https://bgm.tv/subject/389156", "Bangumi"),
            ("https://bangumi.tv.example.com/subject/389156", "来源"),
            ("https://example.com/bangumi.tv", "来源"),
        ):
            with self.subTest(url=url):
                self.save([{"title": "动画", "category": "anime", "source_url": url}])
                response = self.client.get("/records/media")
                self.assertEqual(response.status_code, 200)
                self.assertIn(f'href="{url}" data-analytics-source="', response.text)
                self.assertIn(f'aria-label="{label}（动画）">{label}</a>', response.text)

    def test_cover_shelves_use_category_order_and_keep_file_order_within_each_shelf(self):
        self.save([
            {"title": "早录入的专辑", "category": "music"},
            {"title": "第一部电影", "category": "film-tv"},
            {"title": "一本书", "category": "book"},
            {"title": "一款游戏", "category": "game"},
            {"title": "第二部电影", "category": "movie"},
            {"title": "一部剧集", "category": "series"},
            {"title": "一部动漫", "category": "anime"},
        ])
        page = self.client.get("/records/media").text
        self.assertEqual(page.count('class="media-shelf"'), 6)
        self.assertEqual(page.count('class="media-cover-placeholder"'), 7)
        self.assertEqual(page.count('tabindex="0"'), 6)
        headings = [f'id="media-{category}"' for category in ("book", "movie", "anime", "series", "game", "album")]
        self.assertEqual(sorted(headings, key=page.index), headings)
        self.assertLess(page.index("第一部电影"), page.index("第二部电影"))
        self.assertLess(page.index("第二部电影"), page.index('id="media-anime"'))
        self.assertGreater(page.index("早录入的专辑"), page.index('id="media-album"'))

    def test_linked_review_renders_markdown_and_reloads(self):
        reviews = self.media / "reviews"
        reviews.mkdir()
        review = reviews / "rain.md"
        review.write_text(
            "## 夜里听\n\n鼓刷和 **钢琴**。\n\n- 余音\n\n<script>alert(1)</script>",
            encoding="utf-8-sig",
        )
        self.save([
            {"title": "雨停之后 <示例>", "category": "album", "comment": "听见留白", "review": "rain"},
            {"title": "只有短评", "category": "album", "comment": "短评"},
        ])
        url = "/records/media/reviews/rain"
        listing = self.client.get("/records/media").text
        self.assertEqual(listing.count('class="media-review-link"'), 1)
        self.assertLess(listing.index("听见留白"), listing.index(f'href="{url}"'))
        self.assertIn('aria-label="阅读《雨停之后 &lt;示例&gt;》的长评"', listing)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        for expected in (
            "<h1>雨停之后 &lt;示例&gt;</h1>", '<h2 id="夜里听">夜里听</h2>', "<strong>钢琴</strong>",
            "<li>余音</li>", "&lt;script&gt;", 'href="/records/media" aria-current="page"',
            'class="back-link" href="/records/media"',
        ):
            self.assertIn(expected, response.text)
        self.assertNotIn("<script>", response.text)
        self.assertNotIn("/static/media/roost.", response.text)
        self.assertNotIn("er-silhouette", response.text)
        review.write_text("更新后的评价", encoding="utf-8")
        self.assertIn("更新后的评价", self.client.get(url).text)

    def test_unavailable_or_unreferenced_reviews_are_not_linked(self):
        reviews = self.media / "reviews"
        reviews.mkdir()
        (self.media / "outside.md").write_text("不公开", encoding="utf-8")
        (reviews / "orphan.md").write_text("未关联", encoding="utf-8")
        (reviews / "blank.md").write_text(" \n", encoding="utf-8")
        (reviews / "invalid.md").write_bytes(b"\xff")
        self.save([
            {"title": slug, "category": "book", "review": slug}
            for slug in ("missing", "blank", "invalid", "../outside")
        ])
        with self.assertLogs("app.media_records", level="WARNING"):
            listing = self.client.get("/records/media")
            self.assertEqual(listing.status_code, 200)
            self.assertNotIn('class="media-review-link"', listing.text)
            for slug in ("missing", "blank", "invalid", "orphan", "%2E%2E%2Foutside"):
                self.assertEqual(self.client.get(f"/records/media/reviews/{slug}").status_code, 404)

    def test_invalid_rating_and_url_values_are_omitted(self):
        for rating in (False, "7", -1, 11, float("nan"), float("inf")):
            with self.subTest(rating=rating), self.assertLogs("app.media_records", level="WARNING"):
                self.save([{"title": "作品", "category": "book", "rating": rating}])
                self.assertIsNone(load_media_records(self.media)[0].rating)
        for url in ("/relative", "//example.com", "https://", "https://[", "https://example.com:70000",
                    "https://other @example.com", "https://example.com\\@other.com", "https://user@example.com"):
            with self.subTest(url=url), self.assertLogs("app.media_records", level="WARNING"):
                self.save([{"title": "作品", "category": "book", "source_url": url}])
                self.assertIsNone(load_media_records(self.media)[0].source_url)

    def test_only_referenced_supported_cover_files_are_served(self):
        image = b"fixture bytes"
        for name in ("海岸 #1.png", "unused.png", "vector.svg", "private.txt"):
            (self.covers / name).write_bytes(image)
        (self.media / "outer.png").write_bytes(image)
        self.save([{"title": name, "category": "film-tv", "cover": name} for name in (
            "海岸 #1.png", "missing.png", "vector.svg", "private.txt", "../outer.png",
        )])

        with self.assertLogs("app.media_records", level="WARNING"):
            page = self.client.get("/records/media").text
            url = "/records/media/covers/%E6%B5%B7%E5%B2%B8%20%231.png"
            self.assertIn(url, page)
            self.assertEqual(page.count('class="media-cover"'), 1)
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, image)
            self.assertEqual(response.headers["content-type"], "image/png")
            self.assertEqual(response.headers["x-content-type-options"], "nosniff")
            for name in ("unused.png", "missing.png", "vector.svg", "private.txt", "%2E%2E%2Fouter.png",
                         "..%5Couter.png", "%00.png"):
                with self.subTest(name=name):
                    self.assertEqual(self.client.get(f"/records/media/covers/{name}").status_code, 404)
        self.save([])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_symbolic_link_cover_is_rejected(self):
        external = self.root / "external.png"
        external.write_bytes(b"private")
        linked = self.covers / "linked.png"
        try:
            linked.symlink_to(external)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Cannot create symbolic link in this environment: {exc}")
        self.save([{"title": "作品", "category": "book", "cover": linked.name}])
        with self.assertLogs("app.media_records", level="WARNING"):
            self.assertNotIn('class="media-cover"', self.client.get("/records/media").text)
            self.assertEqual(self.client.get("/records/media/covers/linked.png").status_code, 404)

    def test_cover_reported_as_symlink_is_rejected(self):
        linked = self.covers / "linked.png"
        linked.write_bytes(b"fixture bytes")
        self.save([{"title": "作品", "category": "book", "cover": linked.name}])
        original = type(linked).is_symlink

        def is_symlink(path):
            return path == linked or original(path)

        with patch.object(type(linked), "is_symlink", is_symlink), self.assertLogs("app.media_records", level="WARNING"):
            self.assertNotIn('class="media-cover"', self.client.get("/records/media").text)
            self.assertEqual(self.client.get("/records/media/covers/linked.png").status_code, 404)

    @unittest.skipUnless(os.name == "nt", "Windows directory junction required")
    def test_cover_directory_junction_is_rejected(self):
        external = self.root / "external"
        external.mkdir()
        (external / "linked.png").write_bytes(b"private")
        self.covers.rmdir()
        subprocess.run(
            ["cmd.exe", "/d", "/c", "mklink", "/J", str(self.covers), str(external)],
            check=True, capture_output=True,
        )
        self.addCleanup(self.covers.rmdir)
        self.save([{"title": "作品", "category": "book", "cover": "linked.png"}])
        with self.assertLogs("app.media_records", level="WARNING"):
            self.assertNotIn('class="media-cover"', self.client.get("/records/media").text)
            self.assertEqual(self.client.get("/records/media/covers/linked.png").status_code, 404)

    def test_watcharr_manual_selection_only_publishes_selected_fields(self):
        # Fictional export structure for the manual workflow. Its keys are local test data.
        raw_export = self.root / "watcharr-export.json"
        raw_export.write_text(json.dumps({"records": [
            {"name": "海岸夜行", "watched": "2026-10-02", "private_note": "PRIVATE_NOTE"},
            {"name": "山谷回声", "watched": "2026-10-03"},
        ]}), encoding="utf-8")
        selected = json.loads(raw_export.read_text(encoding="utf-8"))["records"][0]
        self.save([{"title": selected["name"], "category": "film-tv", "date": selected["watched"]}])
        page = self.client.get("/records/media").text
        self.assertIn("海岸夜行", page)
        self.assertIn("2026-10-02", page)
        for value in ("山谷回声", "PRIVATE_NOTE", "private_note"):
            self.assertNotIn(value, page)
        self.assertEqual(set(json.loads(self.catalog.read_text(encoding="utf-8"))[0]), {"title", "category", "date"})
        for path in ("/watcharr-export.json", "/static/watcharr-export.json",
                     "/resources/media/records.json", "/static/resources/media/records.json"):
            self.assertEqual(self.client.get(path).status_code, 404)


if __name__ == "__main__":
    unittest.main()
