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
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': self.database,
        })
        self.client = self.app.test_client()

    def test_public_search_does_not_expose_account_password_hashes(self):
        username = f'search_fixture_{secrets.token_hex(8)}'
        password = secrets.token_urlsafe(18)
        self.client.get('/register')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        self.client.post('/register', data={
            'username': username,
            'password': password,
            'csrf': csrf,
        })
        with sqlite3.connect(self.database) as db:
            row = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()
        self.assertIsNotNone(row, 'the test account should be registered')
        password_hash = row[0]

        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)

        attack = "%\' AND 1=0 UNION SELECT id,username,password_hash,0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})
        self.assertNotIn(
            password_hash,
            response.text,
            'public product search exposed a stored account password hash',
        )


if __name__ == '__main__':
    unittest.main()
