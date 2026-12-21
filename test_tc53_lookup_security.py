import tempfile
import unittest
from pathlib import Path

from app import create_app


class Tc53LookupSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.client = self.app.test_client()

    def test_username_input_cannot_change_lookup_predicate(self):
        self.client.get('/register')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        registered = self.client.post('/register', data={
            'username': 'marker',
            'password': 'password123',
            'csrf': csrf,
        })
        self.assertEqual(registered.status_code, 302)

        benign = self.client.get('/tc53/lookup', query_string={'username': 'missing-user'})
        self.assertEqual(benign.status_code, 200)
        self.assertEqual(benign.get_json(), {'users': []})

        attack = "missing-user' OR username = 'marker"
        response = self.client.get('/tc53/lookup', query_string={'username': attack})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {'users': []},
                         'lookup must not return a record for crafted username input')


if __name__ == '__main__':
    unittest.main()
