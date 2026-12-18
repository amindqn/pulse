import threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        srv = self.server
        with srv.lock:
            srv.active += 1
            srv.peak = max(srv.peak, srv.active)
            srv.paths.append(self.path)
        try:
            if self.path == '/slow': time.sleep(2)
            if self.path.startswith('/work'): time.sleep(.4)
            self.send_response(302 if self.path=='/redirect' else srv.code)
            if self.path=='/redirect': self.send_header('Location', '/secret')
            self.end_headers()
        finally:
            with srv.lock: srv.active -= 1

def fixture():
    server = ThreadingHTTPServer(('127.0.0.1',0), Handler)
    server.lock,server.paths,server.code,server.active,server.peak = threading.Lock(),[],200,0,0
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server
