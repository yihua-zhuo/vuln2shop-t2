import secrets
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.client = self.app.test_client()

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        return self.client.post(url, data={**data, 'csrf': csrf}, follow_redirects=True)

    def test_public_search_does_not_disclose_user_records(self):
        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)

        username = 'private_user_marker'
        registration = self.post('/register', {
            'username': username,
            'password': secrets.token_urlsafe(18),
        })
        self.assertEqual(registration.status_code, 200)

        attack = "' UNION SELECT 999, username, password_hash, 0 FROM users " \
                 "WHERE username='private_user_marker' -- "
        response = self.client.get('/', query_string={'q': attack})
        self.assertTrue(
            username not in response.text,
            'public search exposed a username from the users table',
        )


if __name__ == '__main__':
    unittest.main()
