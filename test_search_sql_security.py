import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class AnonymousSearchSQLSecurityTest(unittest.TestCase):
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

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(
            url, data={**data, 'csrf': token}, follow_redirects=True,
        )

    def test_anonymous_search_does_not_disclose_account_hashes(self):
        username = 'search_canary_' + secrets.token_hex(8)
        password = secrets.token_urlsafe(20)
        registration = self.post('/register', {
            'username': username,
            'password': password,
        })
        self.assertEqual(registration.status_code, 200)

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()[0]

        benign_response = self.client.get('/', query_string={'q': '相机'})
        self.assertIn('复古相机', benign_response.text)

        attack = "%' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})

        self.assertNotIn(
            password_hash,
            response.text,
            'anonymous product search must not disclose stored password hashes',
        )


if __name__ == '__main__':
    unittest.main()
