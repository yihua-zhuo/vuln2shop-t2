import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchXssTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.client = create_app(config).test_client()

    def test_search_query_is_not_rendered_as_html(self):
        ordinary_response = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary_response.status_code, 200)
        self.assertIn('咖啡豆 500g', ordinary_response.text)

        attack = '<script>0</script>'
        attack_response = self.client.get('/', query_string={'q': attack})
        self.assertEqual(attack_response.status_code, 200)
        self.assertNotIn(
            attack,
            attack_response.text,
            'search query is rendered as raw HTML',
        )


if __name__ == '__main__':
    unittest.main()

# edited by a reviewer
