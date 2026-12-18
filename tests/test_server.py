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
        cls.proc.wait(timeout=5)

    def test_health(self):
        with urlopen(self.url+'/api/v1/health') as response:
            self.assertTrue(json.load(response)['data']['ok'])
