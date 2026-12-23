import unittest

from app.article_navigation import prepare_html_navigation


class NavigationTests(unittest.TestCase):
    def test_headings_keep_scripts_and_duplicate_ids(self):
        source = '<div id="evara-reader-section-1"></div><h2 id="same">A &amp; B</h2><h2 id="same">A &amp; B</h2><script>const x = "<h2>fake</h2>";</script>'
        body, toc = prepare_html_navigation(source)
        self.assertEqual([item['label'] for item in toc], ['A & B', 'A & B'])
        self.assertEqual([item['id'] for item in toc], ['evara-reader-section-1-x', 'evara-reader-section-2'])
        self.assertIn('<script>const x = "<h2>fake</h2>";</script>', body)
        self.assertIn('<span id="evara-reader-section-2"></span><h2 id="same">', body)

    def test_no_headings(self):
        source = '<p>text</p>'
        self.assertEqual(prepare_html_navigation(source), (source, []))
