import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class AnonymousSearchSqlInjectionTest(unittest.TestCase):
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
        self.username = 'search-hash-probe'

    def register_anonymous_user(self):
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        password = secrets.token_urlsafe(18)
        response = self.client.post('/register', data={
            'username': self.username,
            'password': password,
            'csrf': csrf,
        })
        self.assertEqual(response.status_code, 302)
        with sqlite3.connect(self.database) as db:
            row = db.execute(
                'SELECT password_hash FROM users WHERE username = ?',
                (self.username,),
            ).fetchone()
        self.assertIsNotNone(row)
        return row[0]

    def test_anonymous_search_does_not_render_account_password_hash(self):
        password_hash = self.register_anonymous_user()

        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)

        attack = "' UNION SELECT id, username, password_hash, 0 FROM users --"
        response = self.client.get('/', query_string={'q': attack})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            password_hash in response.text,
            'search response exposed a registered password hash',
        )


if __name__ == '__main__':
    unittest.main()
