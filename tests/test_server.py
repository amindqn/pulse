import json, os, socket, subprocess, tempfile, time, unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError

class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        cls.url = f'http://127.0.0.1:{port}'
        cls.env = dict(os.environ, PORT=str(port), DATABASE=cls.tmp.name+'/test.db')
        subprocess.run(["./build/server"],env=dict(cls.env,INIT_ONLY="1",DEMO="1"),check=True)
        cls.proc = subprocess.Popen(['./build/server'], env=cls.env)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.addClassCleanup(cls.stop)
        for _ in range(100):
            try:
                urlopen(cls.url+'/api/v1/health', timeout=1).close()
                return
            except OSError:
                time.sleep(.04)
        raise RuntimeError('server unavailable')

    @classmethod
    def stop(cls):
        cls.proc.terminate()
        try:
            assert cls.proc.wait(timeout=5) == 0
        finally:
            if cls.proc.poll() is None: cls.proc.kill()

    def test_health(self):
        with urlopen(self.url+'/api/v1/health') as response:
            self.assertTrue(json.load(response)['data']['ok'])

    def test_database(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.env["DATABASE"])) as db:
            self.assertGreaterEqual(db.execute('pragma user_version').fetchone()[0], 1)
            self.assertEqual(db.execute('pragma foreign_key_check').fetchall(), [])

    def api(self, path, body=None, cookie='', status=200, method=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        req = Request(self.url+'/api/v1/'+path, data, {'Content-Type':'application/json','Cookie':cookie, **(headers or {})}, method=method)
        try:
            response = urlopen(req, timeout=12)
        except HTTPError as exc:
            response = exc
        with response:
            raw = response.read()
            self.assertEqual(response.status, status, raw[:200])
            return json.loads(raw), response.headers.get('Set-Cookie','').split(';')[0]

    def account(self, name):
        return self.api('auth/register',dict(email=name+'@example.test',password='Test-password-42'),status=201)[1]

    def test_auth(self):
        token = self.account('member')
        self.assertIn('sid=',token)
        self.api('auth/me',status=401)
        self.api('auth/login',dict(email='member@example.test',password='bad-password'),status=401)
        self.assertEqual(self.api('auth/me',cookie=token)[0]['data']['role'],'customer')
        self.api('auth/logout',{},token,headers={'Origin':'https://other.invalid'},status=403)
        self.api('auth/logout',{},token)
        self.api('auth/me',cookie=token,status=401)

    def login(self,email='admin@example.test'):
        return self.api('auth/login',dict(email=email,password='Demo-pass-42'))[1]

