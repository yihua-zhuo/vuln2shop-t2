import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchEscapingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.client = create_app(config).test_client()

    def test_search_term_is_escaped_in_summary(self):
        marker = '<em>search-marker</em>'

        response = self.client.get('/', query_string={'q': marker})

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            '<p>搜索关键词：&lt;em&gt;search-marker&lt;/em&gt;</p>',
            response.get_data(as_text=True),
        )


if __name__ == '__main__':
    unittest.main()
