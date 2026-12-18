import json, os, socket, subprocess, tempfile, time, unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError

class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fixture import fixture
        cls.http = fixture()
        cls.addClassCleanup(cls.http.server_close)
        cls.addClassCleanup(cls.http.shutdown)
        cls.tmp = tempfile.TemporaryDirectory()
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        cls.url = f'http://127.0.0.1:{port}'
        cls.env = dict(os.environ,PULSE_FIXTURE_PORT=str(cls.http.server_port), PORT=str(port), DATABASE=cls.tmp.name+'/test.db')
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

    def login(self,email='admin@example.test'):
        return self.api('auth/login',dict(email=email,password='Demo-pass-42'))[1]

    def monitor(self, path='/ok'):
        return dict(name='API',url='http://fixture.test'+path,interval=10,timeout=1,expected=200)

    def test_validation(self):
        token = self.account('owner')
        for url in ['file:///tmp/x','http://localhost','http://127.0.0.1','http://169.254.169.254','http://[::1]','https://a.com@localhost','http://10.1.1.1','http://2130706433','http://fixture.test:8080','http://0x7f.0.0.1']:
            self.api('monitors',dict(self.monitor(),url=url),token,400)
        for key in ('timeout','interval','expected'):
            self.api('monitors',dict(self.monitor(),**{key:-1}),token,400)
        mid = self.api('monitors',self.monitor(),token,201)[0]['data']['id']
        self.api('monitors/pause',{'id':mid},self.account('other'),404)
        self.api('monitors/pause',{'id':mid},token)
        self.api('monitors',dict(self.monitor(),id=mid,name='Edited'),token)
        self.api('monitors/delete',{'id':mid},token)

    def wait_for(self, token, match):
        for _ in range(90):
            items = self.api('monitors',cookie=token)[0]['data']
            if match(items): return items
            time.sleep(.09)
        self.fail(str(items)[:500])

    def test_incident_and_recovery(self):
        token = self.account('incident')
        self.http.code = 503
        mid = self.api('monitors',self.monitor(),token,201)[0]['data']['id']
        failed = self.wait_for(token,lambda ms: ms[0]['status']=='offline')[0]
        self.assertEqual(failed['history'][0]['code'],503)
        self.assertIsNone(failed['incidents'][0]['end'])
        self.http.code = 200
        self.api('monitors/resume',{'id':mid},token)
        up = self.wait_for(token,lambda ms: ms[0]['status']=='online')[0]
        self.assertEqual(up['uptime'],50)
        self.assertIsNotNone(up['incidents'][0]['end'])
        self.api('monitors/delete',{'id':mid},token)

    def test_scheduler(self):
        token = self.account('jobs')
        self.http.peak = 0
        for n in range(6):
            self.api('monitors',self.monitor('/work'+str(n)),token,201)
        items = self.wait_for(token,lambda ms: all(m['status']=='online' for m in ms))
        self.assertTrue(2<=self.http.peak<=3,self.http.peak)
        self.assertTrue(all(len(m['history'])==1 for m in items))
        for item in items: self.api('monitors/delete',dict(id=item['id']),token)

    def test_timeout_redirect(self):
        token = self.account('timeout')
        for path in ['/slow','/redirect']:
            self.api('monitors',self.monitor(path),token,201)
        redirect,slow = self.wait_for(token,lambda ms: all(m['status']=='offline' for m in ms))
        self.assertEqual(redirect['history'][0]['code'],302)
        self.assertNotIn('/secret',self.http.paths)
        self.assertEqual(slow['history'][0]['code'],0)
        self.assertTrue(850<=slow['history'][0]['ms']<1900)

    def test_restart_and_retention(self):
        import sqlite3
        from contextlib import closing
        token = self.account('restart')
        mid = self.api('monitors',self.monitor('/restart'),token,201)[0]['data']['id']
        self.wait_for(token,lambda ms: ms[0]['status']=='online')
        self.stop()
        with closing(sqlite3.connect(self.env['DATABASE'])) as db:
            db.execute("UPDATE monitors SET busy=1,due=0 WHERE id=?",(mid,))
            db.executemany("INSERT INTO checks(monitor,ms,code,online) VALUES(?,10,?,?)",
                           [(mid,200 if n%2 else 500,n%2) for n in range(510)])
            db.commit()
            for table,limit in [('checks',500),('incidents',100)]:
                self.assertEqual(db.execute(f'SELECT count(*) FROM {table} WHERE monitor=?',(mid,)).fetchone()[0],limit)
        type(self).proc = subprocess.Popen(['./build/server'],env=self.env)
        for _ in range(70):
            if self.http.paths.count('/restart')>=2: break
            time.sleep(.05)
        self.assertEqual(self.http.paths.count('/restart'),2)
        self.api('monitors/delete',{'id':mid},token)
