import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.app = create_app(config)
        self.client = self.app.test_client()

    def test_search_does_not_render_union_selected_data(self):
        benign_response = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(benign_response.status_code, 200)
        self.assertIn('复古相机', benign_response.text)

        attack = "%' UNION SELECT 999, 'search-injection-marker', 'marker', 1 --"
        response = self.client.get('/', query_string={'q': attack})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('search-injection-marker', response.text)


if __name__ == '__main__':
    unittest.main()

# edited by a reviewer
