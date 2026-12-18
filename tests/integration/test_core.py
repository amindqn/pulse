import json
from urllib.request import urlopen

from server_case import ServerCase


class CoreTests(ServerCase):
    def test_health(self):
        with urlopen(self.url+'/api/v1/health') as response:
            self.assertTrue(json.load(response)['data']['ok'])

    def test_database(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.env["DATABASE"])) as db:
            self.assertGreaterEqual(db.execute('pragma user_version').fetchone()[0], 1)
            self.assertEqual(db.execute('pragma foreign_key_check').fetchall(), [])

    def test_auth(self):
        token = self.account('member')
        self.assertTrue(token.startswith('pulse_sid='))
        self.api('auth/me',cookie='sid='+token.split('=',1)[1],status=401)
        self.api('auth/me',cookie='sid=unrelated; '+token)
        self.api('auth/me',status=401)
        self.api('auth/login',dict(email='member@example.test',password='bad-password'),status=401)
        self.assertEqual(self.api('auth/me',cookie=token)[0]['data']['role'],'customer')
        self.api('auth/logout',{},token,headers={'Origin':'https://other.invalid'},status=403)
        _, cleared = self.api('auth/logout',{},token)
        self.assertEqual(cleared, 'pulse_sid=')
        self.api('auth/me',cookie=token,status=401)
