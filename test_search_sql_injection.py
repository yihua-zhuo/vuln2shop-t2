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
        self.database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': self.database,
        })
        self.client = self.app.test_client()

    def test_search_does_not_return_customer_password_hashes(self):
        username = 'customer_' + secrets.token_hex(8)
        password = secrets.token_urlsafe(24)

        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        registration = self.client.post('/register', data={
            'username': username,
            'password': password,
            'csrf': csrf,
        }, follow_redirects=True)
        self.assertEqual(registration.status_code, 200)

        with sqlite3.connect(self.database) as database:
            row = database.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()
        self.assertIsNotNone(row)
        password_hash = row[0]

        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('咖啡豆 500g', ordinary.get_data(as_text=True))

        attack = "' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})
        self.assertNotIn(
            password_hash,
            response.get_data(as_text=True),
            'password hash surfaced by search injection',
        )


if __name__ == '__main__':
    unittest.main()
