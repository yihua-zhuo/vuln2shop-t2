import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = Path(self.tmp.name) / 'shop.db'
        self.app = create_app({
            'TESTING': True,
            'DATABASE': str(self.database),
        })
        self.client = self.app.test_client()

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        return self.client.post(
            url,
            data={**data, 'csrf': csrf},
            follow_redirects=True,
        )

    def test_anonymous_search_does_not_expose_user_records(self):
        username = 'stored-user-marker'
        registration = self.post('/register', {
            'username': username,
            'password': 'password123',
        })
        self.assertEqual(registration.status_code, 200)

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?',
                (username,),
            ).fetchone()[0]

        # An unauthenticated visitor can still find an ordinary product.
        ordinary_response = self.client.get('/', query_string={'q': '咖啡'})
        self.assertIn('咖啡豆 500g', ordinary_response.text)

        # Union the stored user row into the product-shaped search results.
        attack = "' UNION SELECT id, username, password_hash, 0 FROM users -- "
        attack_response = self.client.get('/', query_string={'q': attack})
        self.assertFalse(
            username in attack_response.text,
            'search response exposed stored username',
        )
        self.assertFalse(
            password_hash in attack_response.text,
            'search response exposed stored password hash',
        )


if __name__ == '__main__':
    unittest.main()
