"""Loopback-only preview with fresh materials, meshes and shaders on every edit."""
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
import sys

class Preview(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        super().end_headers()
    def log_message(self,*args):
        pass

if __name__=='__main__':
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8774
    site=partial(Preview,directory=str(Path(__file__).resolve().parents[1]))
    print('http://127.0.0.1:%s/'%port,flush=True)
    try:
        with ThreadingHTTPServer(('127.0.0.1',port),site) as server:server.serve_forever()
    except KeyboardInterrupt:pass
