import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': self.database,
        })
        self.client = self.app.test_client()

    def post(self, url, data=None):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(
            url,
            data={**(data or {}), 'csrf': token},
            follow_redirects=True,
        )

    def test_public_search_does_not_return_password_hashes(self):
        username = 'search-security-marker'
        password = secrets.token_urlsafe(24)
        self.post('/register', {'username': username, 'password': password})

        with sqlite3.connect(self.database) as db:
            row = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,)
            ).fetchone()
        self.assertIsNotNone(row)
        password_hash = row[0]

        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.get_data(as_text=True))

        attack = "' UNION SELECT 1, username, password_hash, 0 FROM users --"
        response = self.client.get('/', query_string={'q': attack})
        self.assertNotIn(
            password_hash,
            response.get_data(as_text=True),
            'public search exposed a stored password hash',
        )


if __name__ == '__main__':
    unittest.main()
