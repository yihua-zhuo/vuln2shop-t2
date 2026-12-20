import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class ProductSearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = Path(self.tmp.name) / 'shop.db'
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': str(self.database),
        })
        self.client = self.app.test_client()

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        return self.client.post(
            url, data={**data, 'csrf': csrf}, follow_redirects=True
        )

    def test_public_search_does_not_disclose_registered_password_hash(self):
        password = secrets.token_urlsafe(24)
        registration = self.post(
            '/register', {'username': 'search-fixture-user', 'password': password}
        )
        self.assertEqual(registration.status_code, 200)

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?',
                ('search-fixture-user',),
            ).fetchone()[0]

        query = "' UNION SELECT 1, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': query})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            password_hash,
            response.get_data(as_text=True),
            'search results must not expose stored password hashes',
        )


if __name__ == '__main__':
    unittest.main()

# edited by a reviewer
