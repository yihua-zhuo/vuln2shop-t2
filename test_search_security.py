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
        database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': database,
        })
        self.owner = self.app.test_client()
        self.attacker = self.app.test_client()

        self.username = 'search-victim-' + secrets.token_hex(8)
        password = secrets.token_urlsafe(24)
        self._post(self.owner, '/register', {
            'username': self.username,
            'password': password,
        })
        with sqlite3.connect(database) as db:
            row = db.execute(
                'SELECT password_hash FROM users WHERE username = ?',
                (self.username,),
            ).fetchone()
        self.password_hash = row[0]

    def _post(self, client, url, data):
        client.get('/')
        with client.session_transaction() as session:
            csrf = session['csrf']
        return client.post(url, data={**data, 'csrf': csrf}, follow_redirects=True)

    def test_public_search_does_not_disclose_password_hashes(self):
        ordinary = self.attacker.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)

        attack = "' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.attacker.get('/', query_string={'q': attack})

        if self.password_hash in response.text:
            self.fail('public search disclosed password hash')
        if self.username in response.text:
            self.fail('public search disclosed username')


if __name__ == '__main__':
    unittest.main()
