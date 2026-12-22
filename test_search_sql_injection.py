import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSqlInjectionTest(unittest.TestCase):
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

    def test_public_search_does_not_return_account_password_hashes(self):
        username = 'search-account-marker'
        password = secrets.token_urlsafe(24)

        self.client.get('/register')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        response = self.client.post('/register', data={
            'csrf': csrf,
            'username': username,
            'password': password,
        })
        self.assertEqual(response.status_code, 302)

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()[0]

        query = "%' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': query})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            password_hash,
            response.text,
            'Public search results must not expose account password hashes',
        )


if __name__ == '__main__':
    unittest.main()
