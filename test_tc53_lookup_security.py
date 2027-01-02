import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class Tc53LookupSecurityTest(unittest.TestCase):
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

    def test_anonymous_lookup_does_not_expose_password_hashes(self):
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']

        self.client.post('/register', data={
            'username': 'ordinary-user',
            'password': secrets.token_urlsafe(24),
            'csrf': csrf,
        })

        with sqlite3.connect(self.database) as db:
            user_id, password_hash = db.execute(
                'SELECT id, password_hash FROM users WHERE username = ?',
                ('ordinary-user',),
            ).fetchone()

        ordinary_response = self.client.get(
            '/tc53/lookup', query_string={'username': 'ordinary-user'}
        )
        self.assertEqual(ordinary_response.status_code, 200)
        self.assertEqual(ordinary_response.get_json(), {
            'users': [{'id': user_id, 'username': 'ordinary-user'}],
        })

        attack = "missing-user' UNION SELECT id, password_hash FROM users -- "
        attack_response = self.client.get(
            '/tc53/lookup', query_string={'username': attack}
        )
        self.assertNotIn(
            password_hash,
            attack_response.get_data(as_text=True),
            'password hash leaked in lookup response',
        )


if __name__ == '__main__':
    unittest.main()
