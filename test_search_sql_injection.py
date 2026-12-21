import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSQLInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.client = self.app.test_client()

    def test_search_input_cannot_add_a_product_row(self):
        benign = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(benign.status_code, 200)
        self.assertIn('咖啡豆', benign.text)

        marker = 'SQLI'
        attack = "' UNION SELECT 999, char(83,81,76,73), char(83,81,76,73), 0 --"
        response = self.client.get('/', query_string={'q': attack})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(marker, response.text,
                         'Search input must not add unrequested database rows')


if __name__ == '__main__':
    unittest.main()
