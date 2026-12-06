from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


class PersonalContentTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.personal = self.root / 'personal'
        self.footprints = self.root / 'footprints' / 'visits.json'
        self.enterContext(patch('app.main.PERSONAL_DIR', self.personal))
        self.enterContext(patch('app.main.FOOTPRINTS_FILE', self.footprints))
        self.client = self.enterContext(TestClient(app))

    def test_latest_valid_filename_and_safe_multiline_text(self):
        self.personal.mkdir()
        (self.personal / '2026-01-02.txt').write_text('旧介绍', encoding='utf-8')
        (self.personal / '2099-01-02.txt').write_text('最新介绍\n<script>不执行</script>', encoding='utf-8-sig')
        (self.personal / '9999-99-99.txt').write_text('无效日期', encoding='utf-8')
        (self.personal / 'other.txt').write_text('无效文件', encoding='utf-8')
        page = self.client.get('/me').text
        self.assertIn('最新介绍\n&lt;script&gt;不执行&lt;/script&gt;', page)
        self.assertNotIn('旧介绍', page)
        self.assertNotIn('无效日期', page)
        (self.personal / '2099-01-02.txt').write_text('内容更新', encoding='utf-8')
        self.assertIn('内容更新', self.client.get('/me').text)

    def test_missing_empty_and_unreadable_introduction(self):
        self.assertIn('个人介绍暂未填写。', self.client.get('/me').text)
        self.personal.mkdir()
        path = self.personal / '2026-01-01.txt'
        path.write_text('  \n', encoding='utf-8')
        self.assertIn('个人介绍暂未填写。', self.client.get('/me').text)
        path.write_bytes(b'\xff')
        self.assertIn('个人介绍暂时无法读取。', self.client.get('/me').text)

    def test_footprints_file_refresh_and_errors(self):
        empty = self.client.get('/api/footprints')
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json(), [])
        self.assertEqual(empty.headers['cache-control'], 'no-store')
        self.footprints.parent.mkdir()
        self.footprints.write_text('[{"cityId":"x","city":"测试","date":"2026-01-01","note":"记录"}]', encoding='utf-8')
        self.assertEqual(self.client.get('/api/footprints').json()[0]['city'], '测试')
        self.footprints.write_text('[]', encoding='utf-8')
        self.assertEqual(self.client.get('/api/footprints').json(), [])
        for invalid in ('{', '{}'):
            self.footprints.write_text(invalid, encoding='utf-8')
            self.assertEqual(self.client.get('/api/footprints').status_code, 503)
        self.footprints.write_bytes(b'\xff')
        self.assertEqual(self.client.get('/api/footprints').status_code, 503)
