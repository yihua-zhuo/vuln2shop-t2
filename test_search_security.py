import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.client = app.test_client()

    def test_search_term_cannot_change_the_query(self):
        response = self.client.get('/', query_string={'q': "' OR 1=1 --"})

        self.assertEqual(response.status_code, 200)
        self.assertIn('没有找到相关商品', response.text)


if __name__ == '__main__':
    unittest.main()
