import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchOutputEscapingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.app = create_app(config)
        self.client = self.app.test_client()

    def test_search_term_is_not_rendered_as_html(self):
        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('咖啡豆 500g', ordinary.text)
        self.assertIn('搜索关键词：咖啡', ordinary.text)

        attack = '<em>search-marker</em>'
        response = self.client.get('/', query_string={'q': attack})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(attack, response.text)


if __name__ == '__main__':
    unittest.main()
