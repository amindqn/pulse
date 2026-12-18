import json
import os
import socket
import subprocess
import tempfile
import time
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError


class ServerCase(unittest.TestCase):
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

    def login(self,email='admin@example.test'):
        return self.api('auth/login',dict(email=email,password='Demo-pass-42'))[1]
