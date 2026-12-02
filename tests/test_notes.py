from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.notes import current_note, monthly_notes, note_files


class PageElements(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.scripts = []
        self.ids = set()
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a":
            self.links.append(attributes)
        if tag == "script":
            self.scripts.append(attributes.get("src"))
        if "id" in attributes:
            self.ids.add(attributes["id"])


class BlogPageTests(unittest.TestCase):
    def test_home_daily_mood_emoji_and_latest_note(self):
        today = date.today()
        yesterday = today - timedelta(days=1)
        older = today - timedelta(days=2)
        tomorrow = today + timedelta(days=1)
        with TemporaryDirectory() as directory:
            root = Path(directory)
            moods, notes = root / "moods", root / "notes"
            moods.mkdir()
            notes.mkdir()
            signatures = root / "signatures"
            signatures.mkdir()
            signature = signatures / f"{today}.txt"
            signature.write_text("测试签名", encoding="utf-8")
            (moods / f"{yesterday}.txt").write_text("😎", encoding="utf-8")
            (moods / f"{tomorrow}.txt").write_text("🥳", encoding="utf-8")
            (notes / f"{older}.txt").write_text("过去便签", encoding="utf-8")
            latest_note = notes / f"{yesterday}.txt"
            latest_note.write_text("最近便签\n<b>继续</b>", encoding="utf-8")
            (notes / f"{tomorrow}.txt").write_text("未来便签", encoding="utf-8")

            with (
                patch("app.main.MOODS_DIR", moods),
                patch("app.main.NOTES_DIR", notes),
                patch("app.main.SIGNATURES_DIR", signatures),
                TestClient(app) as client,
            ):
                page = client.get("/").text
                self.assertIn("测试签名", page)
                self.assertNotIn("home-mood-emoji", page)
                mood = moods / f"{today}.txt"
                mood.write_text("☀️", encoding="utf-8-sig")
                page = client.get("/").text
                self.assertIn('<span class="home-mood-emoji">☀️</span>', page)
                self.assertIn("最近便签\n&lt;b&gt;继续&lt;/b&gt;", page)
                self.assertIn(f'<time datetime="{yesterday}">{yesterday}</time>', page)
                self.assertEqual(page.count("测试签名"), 1)
                markers = ["☀️", "测试签名", 'id="articles-heading"', 'id="now-heading"']
                positions = [page.index(marker) for marker in markers]
                self.assertEqual(positions, sorted(positions))
                self.assertNotIn("<time", page[page.index('class="home-signature"'):positions[2]])
                for hidden in ("每日心情", "个性签名", "😎", "🥳", "过去便签", "未来便签", "<footer"):
                    self.assertNotIn(hidden, page)
                self.assertIn("<footer", client.get("/now").text)

                mood.write_text("🧘🏽‍♀️", encoding="utf-8")
                self.assertIn('<span class="home-mood-emoji">🧘🏽‍♀️</span>', client.get("/").text)
                for invalid in (b" \n", b"\xff", b"<script>", "🌿☀️".encode(), "旧版心情文本".encode()):
                    mood.write_bytes(invalid)
                    self.assertNotIn("home-mood-emoji", client.get("/").text)
                mood.write_text("🌿", encoding="utf-8")
                signature.unlink()
                page = client.get("/").text
                self.assertNotIn("home-signature", page)
                self.assertNotIn("🌿", page)
                latest_note.write_bytes(b"\xff")
                self.assertIn("暂时无法读取便签", client.get("/").text)

    def test_technical_blog_uses_catalog_on_each_request(self):
        record = {
            "slug": "sample-post",
            "title": "技术样例 <tag>",
            "summary": "摘要 & 示例",
            "paragraphs": ["第一段", "第二段 <tag>"],
        }
        extra = {**record, "slug": "another-post", "title": "另一个样例"}
        with TemporaryDirectory() as directory:
            catalog = Path(directory) / "technical_articles.json"
            with patch("app.main.TECHNICAL_ARTICLES_FILE", catalog), TestClient(app) as client:
                self.assertEqual(client.get("/blog").status_code, 503)
                catalog.write_text("[]", encoding="utf-8")
                self.assertIn("还没有发布技术文章", client.get("/blog").text)
                catalog.write_text(json.dumps([record, extra], ensure_ascii=False), encoding="utf-8")
                page = client.get("/blog").text
                self.assertLess(page.index('href="#sample-post"'), page.index('href="#another-post"'))
                self.assertEqual(page.count("技术样例 &lt;tag&gt;"), 2)
                self.assertIn("摘要 &amp; 示例", page)
                self.assertIn("第二段 &lt;tag&gt;", page)
                self.assertNotIn("<tag>", page)
                self.assertIn('href="#article-index"', page)
                self.assertEqual(client.get("/static/blog.html", follow_redirects=False).status_code, 308)
                self.assertEqual(client.get("/static/blog.html").text, page)
                for invalid in ("{}", "[", json.dumps([record, record])):
                    with self.subTest(catalog=invalid):
                        catalog.write_text(invalid, encoding="utf-8")
                        self.assertEqual(client.get("/blog").status_code, 503)

    def test_signature_updates_on_refresh_and_is_plain_text(self):
        today = date(2026, 11, 30)
        tomorrow = today + timedelta(days=1)
        with TemporaryDirectory() as directory:
            signatures = Path(directory)
            signature = signatures / f"{today}.txt"
            (signatures / f"{tomorrow}.txt").write_text("下一天的签名", encoding="utf-8")
            with (
                patch("app.main.SIGNATURES_DIR", signatures),
                patch("app.main.date") as clock,
                TestClient(app) as client,
            ):
                clock.today.return_value = today
                signature.write_text("第一行\n第二行", encoding="utf-8-sig")
                for path in ("/", "/now", "/me"):
                    response = client.get(path)
                    self.assertIn("第一行\n第二行", response.text)
                    self.assertNotIn("下一天的签名", response.text)
                    self.assertEqual(response.headers["cache-control"], "no-store")
                    self.assertIn('class="site-signature"', response.text)
                signature.write_text('<script>alert("hello")</script> & 新签名', encoding="utf-8")
                for path in ("/", "/now", "/me"):
                    response = client.get(path)
                    self.assertNotIn("第一行", response.text)
                    self.assertIn("&lt;script&gt;", response.text)
                    self.assertIn("&amp; 新签名", response.text)
                    self.assertNotIn("<script>alert", response.text)
                clock.today.return_value = tomorrow
                for path in ("/", "/now", "/me"):
                    page = client.get(path).text
                    self.assertIn("下一天的签名", page)
                    self.assertNotIn("新签名", page)

    def test_unavailable_signature_does_not_break_pages(self):
        today = date.today()
        with TemporaryDirectory() as directory:
            signatures = Path(directory)
            signature = signatures / f"{today}.txt"
            (signatures / f"{today - timedelta(days=1)}.txt").write_text("旧签名", encoding="utf-8")
            with patch("app.main.SIGNATURES_DIR", signatures), TestClient(app) as client:
                for content in (None, b" \n\t", b"\xff"):
                    if content is not None:
                        signature.write_bytes(content)
                    for path in ("/", "/now", "/me"):
                        response = client.get(path)
                        self.assertEqual(response.status_code, 200)
                        self.assertNotIn('class="site-signature"', response.text)
                        self.assertNotIn("旧签名", response.text)
                signature.unlink()
                signature.mkdir()
                self.assertNotIn('class="site-signature"', client.get("/").text)

    def test_page_routes_navigation_and_script_isolation(self):
        paths = ["/", "/now", "/projects", "/blog", "/records/media", "/articles", "/me"]
        page_scripts = {
            "/now": ["/static/app.js"],
            "/projects": ["/static/projects/gallery.js"],
            "/articles": ["/static/articles/carousel.js"],
            "/me": ["/static/vendor/leaflet/leaflet.js", "/static/footprints/footprints.js"],
        }
        with TemporaryDirectory() as directory, patch("app.main.MEDIA_DIR", Path(directory)), TestClient(app) as client:
            for path, title, active in [
                ("/", "EVARA'S BLOG", "/"), ("/now", "正在做", "/now"),
                ("/projects", "个人项目", "/projects"), ("/blog", "技术博客", "/blog"),
                ("/records", "记录", None), ("/me", "个人", "/me"),
                ("/articles", "文章", "/articles"), ("/records/media", "书影音", "/records/media"),
            ]:
                with self.subTest(path=path):
                    response = client.get(path)
                    self.assertEqual(response.status_code, 200)
                    self.assertIn(title, response.text)
                    document = PageElements(response.text)
                    # The brand and content links are outside the primary navigation.
                    nav_html = response.text.split('<nav class="site-nav"', 1)[1].split('</nav>', 1)[0]
                    nav = PageElements(nav_html).links
                    self.assertEqual([link["href"] for link in nav], paths)
                    self.assertEqual([link["href"] for link in nav if link.get("aria-current") == "page"], [active] if active else [])
                    self.assertEqual(document.scripts, page_scripts.get(path, []))
                    self.assertNotIn("宇宙探索", response.text)
            records = client.get("/records").text
            self.assertEqual(records.count('href="/articles"'), 2)
            self.assertIn('href="/records/media"', records)
            for path in ("/records/media", "/me"):
                self.assertIn("还", client.get(path).text)
            technical_blog = client.get("/blog").text
            for anchor in ("ai-coding-workflow", "data-structure-as-ai-api"):
                self.assertIn(f'href="#{anchor}"', technical_blog)
                self.assertIn(f'<article class="journal-article" id="{anchor}"', technical_blog)
            self.assertEqual(client.get("/static/technical-blog.css").status_code, 200)
            self.assertIn("个人足迹", client.get("/me").text)
            old = client.get("/static/me.html", follow_redirects=False)
            self.assertEqual(old.status_code, 307)
            self.assertEqual(old.headers["location"], "/me")
            self.assertIn("个人足迹", client.get("/static/me.html").text)
            for resource in ("/static/style.css", "/static/app.js", "/static/me.css", "/static/me.js", "/static/me-scene.js"):
                self.assertEqual(client.get(resource).status_code, 200)
            for resource in (*page_scripts["/me"], "/static/vendor/leaflet/leaflet.css", "/static/footprints/footprints.css"):
                self.assertEqual(client.get(resource).status_code, 200)
            map_config = client.get("/static/footprints/map.json").json()
            self.assertEqual(map_config["image"]["src"], "/static/footprints/atlas.svg")
            atlas = client.get(map_config["image"]["src"])
            self.assertEqual(atlas.status_code, 200)
            self.assertIn("image/svg+xml", atlas.headers["content-type"])
            province_ids = {province["id"] for province in map_config["provinces"]}
            self.assertIn("sc", province_ids)
            self.assertTrue(all(city["province"] in province_ids for city in map_config["cities"]))

    def test_project_gallery_uses_real_site_examples_and_local_posters(self):
        with TestClient(app) as client:
            page = client.get("/projects").text
            self.assertNotIn("以博客现有栏目为示例", page)
            links = [
                link["href"] for link in PageElements(page).links
                if "project-link" in link.get("class", "").split()
            ]
            self.assertEqual(links, ["/", "/now", "/me#footprints-heading", "/records"])
            for link in links:
                response = client.get(link)
                self.assertEqual(response.status_code, 200, link)
                if "#" in link:
                    self.assertIn(f'id="{link.split("#", 1)[1]}"', response.text)
            for asset in ("home", "now", "footprints", "records"):
                url = f"/static/projects/{asset}.webp"
                self.assertIn(f'src="{url}"', page)
                poster = client.get(url)
                self.assertEqual(poster.status_code, 200, url)
                self.assertEqual(poster.headers["content-type"], "image/webp")

    def test_home_remains_available_when_notes_cannot_be_read(self):
        with patch("app.main.current_note", side_effect=OSError("notes unavailable")), TestClient(app) as client:
            home = client.get("/")
            self.assertEqual(home.status_code, 200)
            self.assertIn("暂时无法读取便签", home.text)
            self.assertIn('href="/now"', home.text)

    def test_personal_page_does_not_read_notes(self):
        with patch("app.main.current_note", side_effect=OSError("notes unavailable")), TestClient(app) as client:
            response = client.get("/me")
            self.assertEqual(response.status_code, 200)
            self.assertIn("EVARA", response.text)
            self.assertIn("保持好奇", response.text)


class NoteReadingTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.notes = Path(self.temp.name)

    def write(self, name: str, content: str):
        (self.notes / name).write_text(content, encoding="utf-8")

    def test_missing_and_empty_directory(self):
        self.assertIsNone(current_note(self.notes, date(2026, 9, 23)))
        self.assertEqual(monthly_notes(self.notes, 2026, 9), [])
        self.assertEqual(note_files(self.notes / "missing"), [])

    def test_latest_note_persists_across_blank_days_and_ignores_future(self):
        self.write("2026-09-20.txt", "第一件事\n下一行")
        self.write("2026-09-24.txt", "将来")
        self.assertEqual(
            current_note(self.notes, date(2026, 9, 23)),
            {"date": "2026-09-20", "content": "第一件事\n下一行"},
        )
        self.assertEqual(current_note(self.notes, date(2026, 9, 19)), None)
        self.assertEqual(current_note(self.notes, date(2026, 9, 24))["date"], "2026-09-24")

    def test_month_is_sorted_and_bad_names_are_ignored(self):
        self.write("2026-09-01.txt", "一")
        self.write("2026-09-23.txt", "二")
        self.write("2026-10-01.txt", "三")
        self.write("2026-02-30.txt", "无效日期")
        self.write("today.txt", "无效名字")
        self.write("2026-9-3.txt", "无效格式")
        self.assertEqual(
            [note["date"] for note in monthly_notes(self.notes, 2026, 9)],
            ["2026-09-23", "2026-09-01"],
        )

    def test_api_and_static_home(self):
        self.write("2026-09-20.txt", "<script>只是文字</script>")
        with patch("app.main.NOTES_DIR", self.notes), patch("app.main.date") as fake_date:
            fake_date.today.return_value = date(2026, 9, 23)
            with TestClient(app) as client:
                home = client.get("/")
                self.assertEqual(home.status_code, 200)
                self.assertIn("正在做", home.text)
                self.assertEqual(client.get("/static/app.js").status_code, 200)
                self.assertEqual(
                    client.get("/api/current").json(),
                    {"today": "2026-09-23", "note": {"date": "2026-09-20", "content": "<script>只是文字</script>"}},
                )
                self.assertEqual(
                    client.get("/api/notes?month=2026-09").json()["notes"][0]["date"],
                    "2026-09-20",
                )
                self.assertEqual(client.get("/api/notes?month=2026-13").status_code, 422)


if __name__ == "__main__":
    unittest.main()
