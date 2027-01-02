import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class ProductSearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({'TESTING': True, 'DATABASE': self.database})
        self.client = self.app.test_client()

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        return self.client.post(url, data={**data, 'csrf': csrf}, follow_redirects=True)

    def test_anonymous_search_does_not_expose_account_password_hashes(self):
        username = 'search-test-' + secrets.token_hex(6)
        password = secrets.token_urlsafe(18)
        registration = self.post('/register', {'username': username, 'password': password})
        self.assertEqual(registration.status_code, 200)

        response = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('咖啡豆 500g', response.text)

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,)
            ).fetchone()[0]

        attack = "x%' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})
        self.assertNotIn(
            password_hash,
            response.text,
            'Unauthenticated product search exposed a password hash',
        )


if __name__ == '__main__':
    unittest.main()
