import secrets
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.app = create_app(config)
        self.client = self.app.test_client()

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(
            url, data={**data, 'csrf': token}, follow_redirects=True,
        )

    def test_public_search_does_not_render_account_password_hashes(self):
        username = f'marker_{secrets.token_hex(8)}'
        password = secrets.token_urlsafe(24)
        self.post('/register', {'username': username, 'password': password})

        payload = "' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': payload})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('scrypt:', response.text)


if __name__ == '__main__':
    unittest.main()
