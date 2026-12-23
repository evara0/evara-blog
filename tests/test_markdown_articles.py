from base64 import b64encode
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from fastapi.testclient import TestClient

from app.markdown_articles import article_asset_path, read_article, render_article
from app.main import app


class ArticleTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.patcher = patch("app.main.MARKDOWN_ARTICLES_DIR", self.root)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.allowlist = self.root / "html-script-allowlist.toml"
        self.enterContext(patch("app.main.HTML_SCRIPT_ALLOWLIST", self.allowlist))
        self.categories = self.root / "categories.json"
        self.enterContext(patch("app.main.BLOG_CATEGORIES_FILE", self.categories))
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def write(self, slug, metadata=None, body="正文"):
        folder = self.root / slug
        folder.mkdir(exist_ok=True)
        (folder / "index.md").write_text("---\n" + (metadata or 'title: 文章\ndate: 2020-01-02\nsummary: 摘要\ntags: [Python, 测试]\n') + "---\n" + body, encoding="utf-8")
        return folder

    def write_html(self, slug, *, published="2020-03-04", summary="HTML 摘要", draft="false"):
        folder = self.root / slug
        folder.mkdir(exist_ok=True)
        date_meta = f'<meta name="date" content="{published}">' if published else ""
        (folder / "index.html").write_text(
            f'<!doctype html><html><head><title>静态 HTML &amp; 文章</title>{date_meta}'
            f'<meta name="description" content="{summary}"><meta name="keywords" content="HTML, 图表">'
            f'<meta name="draft" content="{draft}"><link rel="stylesheet" href="layout.css">'
            '</head><body><h2>正文</h2><img src="image.png" alt=""><script>window.ran = true</script></body></html>',
            encoding="utf-8-sig",
        )
        return folder

    def test_reader_navigation_duplicate_and_empty_headings(self):
        self.write('headings', body='## 重复\n\n正文\n\n## 重复')
        page = self.client.get('/blog/headings').text
        self.assertIn('href="#重复"', page)
        self.assertIn('href="#重复-2"', page)
        self.assertIn('id="重复-2"', page)
        self.assertIn('class="reader-top"', page)
        self.write('empty-headings', body='没有标题的正文')
        page = self.client.get('/blog/empty-headings').text
        self.assertNotIn('id="reader-toc"', page)
        self.assertIn('class="reader-top"', page)

    def test_empty_refresh_order_and_home_limit(self):
        self.assertIn("暂无技术文章", self.client.get("/").text)
        self.assertIn("暂无技术文章", self.client.get("/blog").text)
        for n in range(10):
            self.write(f"post-{n}", f"title: 第{n}篇\ndate: 2020-01-{n+1:02}\nsummary: 摘要\ntags: []\n")
        home = self.client.get("/").text
        listing = self.client.get("/blog").text
        self.assertEqual(home.count('class="article-row"'), 2)
        for n in (8, 9):
            self.assertIn(f'href="/blog/post-{n}"', home)
        for n in range(8):
            self.assertNotIn(f'href="/blog/post-{n}"', home)
        self.assertLess(home.index("第9篇"), home.index("第8篇"))
        self.assertEqual(listing.count('class="article-row"'), 10)
        self.assertIn("data-blog-fragment", listing)
        self.assertIn('href="/articles"', self.client.get("/blog/post-9").text)
        self.assertIn('href="/blog" aria-current="page"', self.client.get("/blog/post-9").text)
        self.assertLess(listing.index("第9篇"), listing.index("第0篇"))
        self.write("post-9", "title: 修改后\ndate: 2020-01-10\nsummary: 摘要\ntags: []\n")
        self.assertIn("修改后", self.client.get("/").text)

    def test_old_technical_blog_bookmarks_link_to_published_markdown(self):
        slug = "ai-coding-workflow"
        self.write(slug, body="第一段\n\n第二段")
        page = self.client.get("/blog").text
        self.assertIn(f'href="/blog/{slug}" id="{slug}" data-blog-fragment', page)
        self.assertNotIn("data-blog-fragment", self.client.get("/").text)
        self.assertNotIn("第二段", page)
        article = self.client.get(f"/blog/{slug}")
        self.assertEqual(article.status_code, 200)
        self.assertIn("<p>第二段</p>", article.text)
        redirect = self.client.get("/static/blog.html", follow_redirects=False)
        self.assertEqual((redirect.status_code, redirect.headers["location"]), (308, "/blog"))
        script = self.client.get("/static/blog-fragments.js")
        self.assertEqual(script.status_code, 200)

    def test_flat_articles_category_assets_and_legacy_urls(self):
        self.categories.write_text(json.dumps({"categories": ["Python", "其他"], "default": "其他", "articles": {}}, ensure_ascii=False), encoding="utf-8")
        (self.root / '2020-01-02-flat.md').write_text('---\ntitle: 平铺文章\ndate: 2020-01-02\nsummary: 摘要\ntags: [Python]\ncategory: Python\n---\n![图片](pic.png)', encoding='utf-8')
        asset = self.root / 'assets' / 'flat' / 'pic.png'
        asset.parent.mkdir(parents=True)
        asset.write_bytes(b'png')
        listing = self.client.get('/blog', params={'category': 'Python'}).text
        self.assertIn('href="/blog/flat"', listing)
        self.assertIn('/blog/flat/assets/pic.png', self.client.get('/blog/flat').text)
        self.assertEqual(self.client.get('/blog/flat/assets/pic.png').content, b'png')
        (self.root / '2020-01-03-wrong.md').write_text('---\ntitle: 错\ndate: 2020-01-02\nsummary: 摘要\ntags: []\n---\n正文', encoding='utf-8')
        self.assertEqual(self.client.get('/blog/wrong').status_code, 404)
        (self.root / '2020-01-02-bad.md').write_text('---\ntitle: 错\ndate: 2020-01-02\nsummary: 摘要\ntags: []\ncategory: 不存在\n---\n正文', encoding='utf-8')
        self.assertEqual(self.client.get('/blog/bad').status_code, 404)
        (self.root / '2021-01-02-flat.html').write_text('x', encoding='utf-8')
        self.assertEqual(self.client.get('/blog/flat').status_code, 404)

    def test_category_directories_take_precedence_and_preserve_assets(self):
        self.categories.write_text(json.dumps({'categories': ['AI', 'Python'], 'default': 'AI', 'directories': {'ai': 'AI', 'python': 'Python'}}), encoding='utf-8')
        folder = self.root / 'ai'
        folder.mkdir()
        article = folder / '2020-01-02-example.md'
        article.write_text('---\ntitle: 示例\ndate: 2020-01-02\nsummary: 摘要\ntags: []\ncategory: Python\n---\n![图片](pic.png)', encoding='utf-8')
        asset = self.root / 'assets' / 'example' / 'pic.png'
        asset.parent.mkdir(parents=True)
        asset.write_bytes(b'image')
        self.assertIn('/blog/example', self.client.get('/blog', params={'category': 'AI'}).text)
        self.assertNotIn('class="article-row"', self.client.get('/blog', params={'category': 'Python'}).text)
        self.assertEqual(self.client.get('/blog/example/assets/pic.png').content, b'image')
        other = self.root / 'python'
        other.mkdir()
        (other / article.name).write_bytes(article.read_bytes())
        self.assertEqual(self.client.get('/blog/example').status_code, 404)
        self.assertEqual(self.client.get('/blog/example/assets/pic.png').status_code, 404)

    def test_category_directory_html_and_unmapped_directory(self):
        self.categories.write_text(json.dumps({'categories': ['AI'], 'default': 'AI', 'directories': {'ai': 'AI'}}), encoding='utf-8')
        folder = self.root / 'ai'
        folder.mkdir()
        (folder / '2020-01-02-demo.html').write_text('---\ntitle: HTML\ndate: 2020-01-02\nsummary: 摘要\ntags: []\n---\n<!doctype html><p>正文</p>', encoding='utf-8')
        self.assertEqual(self.client.get('/blog/demo/assets/index.html').status_code, 200)
        original_is_symlink = Path.is_symlink
        with patch.object(Path, 'is_symlink', lambda path: path == folder or original_is_symlink(path)):
            self.assertEqual(self.client.get('/blog/demo').status_code, 404)
        hidden = self.root / 'unknown'
        hidden.mkdir()
        (hidden / '2020-01-02-hidden.md').write_text('---\ntitle: 隐藏\ndate: 2020-01-02\nsummary: 摘要\ntags: []\n---\n正文', encoding='utf-8')
        self.assertEqual(self.client.get('/blog/hidden').status_code, 404)

    def test_copy_migration_preserves_source_html_and_assets(self):
        from scripts.migrate_flat_articles import migrate
        folder = self.write('legacy', body='![图片](pic.png)')
        (folder / 'pic.png').write_bytes(b'image')
        self.write_html('html-post')
        config = self.root.parent / (self.root.name + '-categories.json')
        self.addCleanup(config.unlink, missing_ok=True)
        config.write_text(json.dumps({'categories': ['Python', '其他'], 'default': '其他', 'articles': {'legacy': 'Python'}}, ensure_ascii=False), encoding='utf-8')
        dest = self.root.parent / (self.root.name + '-flat')
        self.addCleanup(lambda: __import__('shutil').rmtree(dest, ignore_errors=True))
        self.assertEqual(migrate(self.root, dest, config), 2)
        self.assertEqual(read_article(dest, 'legacy').category, '其他')
        self.assertTrue((folder / 'index.md').exists())
        self.assertEqual((dest / 'assets' / 'legacy' / 'pic.png').read_bytes(), b'image')
        with patch('app.main.MARKDOWN_ARTICLES_DIR', dest):
            self.assertEqual(self.client.get('/blog/legacy/assets/pic.png').content, b'image')
            self.assertIn('<!doctype html>', self.client.get('/blog/html-post/assets/index.html').text)
            self.assertEqual(self.client.get('/blog/html-post').status_code, 200)
        with self.assertRaises(ValueError):
            migrate(self.root, dest, config)

    def test_blog_combines_filters_and_keeps_published_options(self):
        self.write("python", "title: Python 入门\ndate: 2020-01-01\nsummary: 编程指南\ntags: [Python, 基础]\ncategory: 自定义\n")
        self.write("other", "title: 数据工程\ndate: 2021-02-01\nsummary: Python 数据\ntags: [数据]\n")
        self.write("draft", "title: 秘密\ndate: 2020-01-01\nsummary: 草稿\ntags: [私人]\ndraft: true\n")
        self.categories.write_text(json.dumps({"categories": ["自定义", "其他"], "default": "其他", "articles": {"python": "其他", "other": "自定义"}}, ensure_ascii=False), encoding="utf-8")
        page = self.client.get("/blog", params={"q": "PYTHON", "tag": "基础", "category": "自定义", "year": "2020"}).text
        self.assertEqual(page.count('class="article-row"'), 1)
        self.assertIn('href="/blog/python" id="python"', page)
        self.assertIn('aria-current="true">自定义</a>', page)
        self.assertNotIn('>私人</a>', page)
        self.assertNotIn('>数据</a>', page)
        self.assertNotIn('type="radio"', page)
        self.assertNotIn('应用筛选</button>', page)
        self.assertIn('aria-label="移除标签 基础"', page)
        self.assertIn('aria-label="移除大类 自定义"', page)
        self.assertIn('aria-label="移除年份 2020"', page)
        self.assertIn('共 1 篇文章', page)
        self.assertIn('<noscript><div class="fallback-options">年份：', page)
        self.assertIn('<noscript><div class="fallback-options">排序：', page)
        self.assertIn('aria-label="移除标签 基础"', page)
        self.assertIn('id="other" data-blog-fragment', page)
        self.assertIn('value="2020" selected', page)
        self.assertIn('没有匹配的文章', self.client.get("/blog?q=不存在").text)
        self.assertIn('href="/blog">清除筛选', page)
        ordered = self.client.get("/blog?sort=oldest").text
        self.assertLess(ordered.index('href="/blog/python" id='), ordered.index('href="/blog/other" id='))
        self.assertIn('class="article-row"', self.client.get("/blog", params={"q": "数据", "tag": "数据", "year": "2021"}).text)
        default_page = self.client.get("/blog", params={"category": "其他"}).text
        self.assertEqual(default_page.count('class="article-row"'), 1)
        self.assertIn('href="/blog/other" id="other"', default_page)
        self.write("other", "title: 数据工程\ndate: 2021-02-01\nsummary: Python 数据\ntags: [数据]\ncategory: 更新\n")
        self.categories.write_text(json.dumps({"categories": ["更新", "其他"], "default": "其他", "articles": {"other": "旧类别"}}, ensure_ascii=False), encoding="utf-8")
        refreshed = self.client.get("/blog", params={"category": "更新"}).text
        self.assertIn('href="/blog/other" id="other"', refreshed)
        self.assertNotIn('>自定义</a>', refreshed)
        self.write("python", "title: Python 入门\ndate: 2020-01-01\nsummary: 编程指南\ntags: [Python, 基础]\n")
        self.write("other", "title: 数据工程\ndate: 2021-02-01\nsummary: Python 数据\ntags: [数据]\n")
        self.categories.write_text('{invalid', encoding="utf-8")
        fallback = self.client.get("/blog").text
        self.assertIn('>Skills</a>', fallback)
        self.assertEqual(fallback.count('class="article-row"'), 2)

    def test_invalid_unpublished_and_missing(self):
        self.write("valid")
        self.write("draft", "title: 草稿\ndate: 2020-01-01\nsummary: 摘要\ntags: []\ndraft: true\n")
        future = (date.today() + timedelta(days=1)).isoformat()
        self.write("future", f"title: 未来\ndate: {future}\nsummary: 摘要\ntags: []\n")
        self.write("invalid", "title: 错误\ndate: bad\nsummary: 摘要\ntags: []\n")
        self.write("bad-draft", "title: 错误\ndate: 2020-01-01\nsummary: 摘要\ntags: []\ndraft: perhaps\n")
        for slug in ("draft", "future", "invalid", "bad-draft", "missing"):
            self.assertEqual(self.client.get(f"/blog/{slug}").status_code, 404)
            self.assertEqual(self.client.get(f"/blog/{slug}/assets/pic.png").status_code, 404)
        self.assertEqual(self.client.get("/blog/valid").status_code, 200)
        for path in ("/", "/blog"):
            for slug in ("draft", "future", "invalid", "bad-draft"):
                self.assertNotIn(f'href="/blog/{slug}"', self.client.get(path).text)

    def test_html_document_uses_shared_catalog_and_isolated_reader(self):
        self.write("markdown")
        folder = self.write_html("html-report")
        (folder / "layout.css").write_text("h2 { color: navy; }", encoding="utf-8")
        (folder / "image.png").write_bytes(b"test image")
        (folder / "private.txt").write_text("private", encoding="utf-8")
        for route in ("/", "/blog"):
            listing = self.client.get(route)
            self.assertLess(listing.text.index("/blog/html-report"), listing.text.index("/blog/markdown"))
            self.assertIn("静态 HTML &amp; 文章", listing.text)
            self.assertIn("2020-03-04", listing.text)
            self.assertIn("<li>图表</li>", listing.text)
        reader = self.client.get("/blog/html-report")
        self.assertEqual(reader.status_code, 200)
        self.assertIn('src="/blog/html-report/assets/index.html?reader=true"', reader.text)
        self.assertIn('index.html?reader=true#evara-reader-section-1', reader.text)
        self.assertIn("sandbox", reader.text)
        self.assertNotIn("window.ran", reader.text)
        document = self.client.get("/blog/html-report/assets/index.html")
        self.assertEqual(document.status_code, 200)
        self.assertIn("<h2>正文</h2>", document.text)
        reading_document = self.client.get("/blog/html-report/assets/index.html?reader=true")
        self.assertIn('<span id="evara-reader-section-1"></span><h2>正文</h2>', reading_document.text)
        self.assertEqual(reading_document.headers["content-security-policy"], document.headers["content-security-policy"])
        self.assertTrue(document.headers["content-security-policy"].startswith("sandbox;"))
        self.assertEqual(document.headers["x-content-type-options"], "nosniff")
        self.assertEqual(self.client.get("/blog/html-report/assets/image.png").content, b"test image")
        style = self.client.get("/blog/html-report/assets/layout.css")
        self.assertEqual(style.status_code, 200)
        self.assertTrue(style.headers["content-type"].startswith("text/css"))
        for route in ("/blog/html-report/assets/private.txt", "/blog/markdown/assets/index.html"):
            self.assertEqual(self.client.get(route).status_code, 404)
        self.write_html("html-report", summary="更新后的摘要")
        self.assertIn("更新后的摘要", self.client.get("/blog/html-report").text)

    def test_unpublished_html_and_markdown_precedence(self):
        for slug, fields in (
            ("draft-html", {"draft": "true"}),
            ("future-html", {"published": (date.today() + timedelta(days=1)).isoformat()}),
            ("undated-html", {"published": ""}),
        ):
            self.write_html(slug, **fields)
            for route in (f"/blog/{slug}", f"/blog/{slug}/assets/index.html"):
                self.assertEqual(self.client.get(route).status_code, 404)
            self.assertNotIn(f"/blog/{slug}", self.client.get("/blog").text)
        both = self.write_html("both")
        (both / "layout.css").write_text("p { color: navy; }", encoding="utf-8")
        self.write("both", body="Markdown 正文")
        self.assertIn("Markdown 正文", self.client.get("/blog/both").text)
        self.assertEqual(self.client.get("/blog/both/assets/index.html").status_code, 404)
        self.assertEqual(self.client.get("/blog/both/assets/layout.css").status_code, 404)

    def test_html_scripts_require_an_exact_per_article_allowlist(self):
        folder = self.write_html("approved")
        self.write_html("unapproved")
        source = folder / "index.html"
        original = source.read_text(encoding="utf-8-sig")
        digest = b64encode(sha256(b"window.ran = true").digest()).decode("ascii")
        approved = f'[approved]\nscript_hashes = ["sha256-{digest}"]\n'

        def check(slug, expected):
            reader = self.client.get(f"/blog/{slug}")
            self.assertEqual(reader.status_code, 200)
            self.assertEqual('sandbox="allow-scripts"' in reader.text, expected)
            doc = self.client.get(f"/blog/{slug}/assets/index.html")
            self.assertEqual(doc.status_code, 200)
            policy = doc.headers["content-security-policy"]
            embedded = self.client.get(f"/blog/{slug}/assets/index.html?reader=true")
            self.assertEqual(embedded.headers["content-security-policy"], policy)
            self.assertIn("<script>window.", embedded.text)
            self.assertTrue(policy.startswith("sandbox allow-scripts;" if expected else "sandbox;"))
            self.assertEqual(f"script-src 'sha256-{digest}'" in policy, expected)
            self.assertNotIn("allow-same-origin", policy)

        check("approved", False)
        self.allowlist.write_text(approved, encoding="utf-8")
        check("approved", True)
        check("unapproved", False)
        for invalid in (
            original.replace("window.ran = true", "window.ran = false"),
            original.replace("</body>", "<script>window.second = true</script></body>"),
            original.replace("</body>", '<script src="external.js"></script></body>'),
        ):
            source.write_text(invalid, encoding="utf-8")
            check("approved", False)
        source.write_text(original, encoding="utf-8")
        check("approved", True)
        for invalid in ('[approved]\nscript_hashes = ["unsafe-inline"]', "[approved"):
            self.allowlist.write_text(invalid, encoding="utf-8")
            check("approved", False)
        self.allowlist.unlink()
        check("approved", False)

    def test_markdown_and_safe_images(self):
        folder = self.write("demo", body="# 重复\n\n## 重复\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n```python\nprint(1)\n```\n\n![图](./pic.png)\n\n<script>alert(1)</script>")
        (folder / "pic.png").write_bytes(b"png data")
        (folder / "private.txt").write_text("secret", encoding="utf-8")
        response = self.client.get("/blog/demo")
        self.assertEqual(response.status_code, 200)
        for expected in ('id="重复"', 'id="重复-2"', 'href="#重复-2"', '<table>', '<code class="language-python">', '/blog/demo/assets/pic.png', '&lt;script&gt;'):
            self.assertIn(expected, response.text)
        self.assertNotIn('<script>alert', response.text)
        image = self.client.get("/blog/demo/assets/pic.png")
        self.assertEqual(image.content, b"png data")
        self.assertEqual(image.headers["content-type"], "image/png")
        for path in ("private.txt", "index.md", "../private.png", ".hidden.png", "missing.png"):
            self.assertIsNone(article_asset_path(self.root, "demo", path))
        self.assertIsNone(read_article(self.root, "../demo"))
        article = read_article(self.root, "demo")
        self.assertIsNotNone(article)
        html, _ = render_article(article)
        self.assertNotIn('<script>', html)

    def test_metadata_is_escaped(self):
        self.write("escape", 'title: "<script>bad</script>"\ndate: 2020-01-01\nsummary: "<b>bad</b>"\ntags: ["<tag>"]\n')
        for path in ("/", "/blog", "/blog/escape"):
            response = self.client.get(path)
            self.assertNotIn("<script>bad", response.text)
            self.assertIn("&lt;script&gt;", response.text)

    def test_resource_traversal_and_symlink_escape(self):
        folder = self.write("demo", body="![bad](../secret.png)\n\n![good](./nested/pic.png)")
        (folder / "nested").mkdir()
        (folder / "nested" / "pic.png").write_bytes(b"image")
        (self.root / "secret.png").write_bytes(b"secret")
        self.assertEqual(self.client.get("/blog/demo/assets/nested/pic.png").content, b"image")
        self.assertEqual(self.client.get("/blog/demo/assets/%2e%2e/secret.png").status_code, 404)
        self.assertNotIn("secret.png", self.client.get("/blog/demo").text)
        try:
            (folder / "link.png").symlink_to(self.root / "secret.png")
        except OSError:
            return  # Windows may not grant permission to create symbolic links.
        self.assertEqual(self.client.get("/blog/demo/assets/link.png").status_code, 404)


if __name__ == "__main__":
    unittest.main()
