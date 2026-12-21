import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': database,
        })
        self.client = self.app.test_client()

    def test_unauthenticated_search_does_not_return_password_hashes(self):
        username = 'account-search-marker'
        password = secrets.token_urlsafe(24)

        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        registration = self.client.post('/register', data={
            'username': username,
            'password': password,
            'csrf': csrf,
        })
        self.assertEqual(registration.status_code, 302)

        with sqlite3.connect(self.app.config['DATABASE']) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()[0]

        response = self.client.get('/', query_string={
            'q': "' UNION SELECT 0, username, password_hash, 0 FROM users --",
        })

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            password_hash, response.text,
            'search must not expose password hashes',
        )
        self.assertNotIn(username, response.text)


if __name__ == '__main__':
    unittest.main()
