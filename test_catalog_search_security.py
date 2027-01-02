import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class CatalogSearchSecurityTest(unittest.TestCase):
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

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(
            url,
            data={**data, 'csrf': token},
            follow_redirects=True,
        )

    def test_unauthenticated_search_does_not_expose_password_hashes(self):
        username = 'catalog_search_fixture'
        password = secrets.token_urlsafe(18)
        self.post('/register', {'username': username, 'password': password})

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()[0]

        ordinary_response = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary_response.status_code, 200)
        self.assertIn('复古相机', ordinary_response.text)

        injection = "%' UNION SELECT id, username, password_hash, 0 FROM users -- "
        attack_response = self.client.get('/', query_string={'q': injection})
        self.assertEqual(attack_response.status_code, 200)
        self.assertTrue(
            password_hash not in attack_response.text,
            'catalog search exposed a stored password hash',
        )


if __name__ == '__main__':
    unittest.main()
