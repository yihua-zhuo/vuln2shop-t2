import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({'TESTING': True, 'DATABASE': self.database})
        self.client = self.app.test_client()

        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        self.client.post('/register', data={
            'username': 'customer-hash-marker',
            'password': 'password123',
            'csrf': csrf,
        })
        with sqlite3.connect(self.database) as db:
            self.password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?',
                ('customer-hash-marker',),
            ).fetchone()[0]

    def test_public_search_does_not_disclose_customer_password_hashes(self):
        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)

        attack = "no-such-product%' UNION SELECT 999, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            self.password_hash,
            response.text,
            'search results must not disclose customer password hashes',
        )
        self.assertNotIn('customer-hash-marker', response.text)


if __name__ == '__main__':
    unittest.main()
