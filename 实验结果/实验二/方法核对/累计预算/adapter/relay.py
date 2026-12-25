"""Local HTTP bridge in the network-isolated client container."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import base64
import json
import sys
import threading

lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        if self.path.split('?', 1)[0] != '/v1/messages':
            self.send_error(404)
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 4 * 1024 * 1024:
                self.send_error(413)
                return
            body = json.loads(self.rfile.read(size))
            with lock:
                print(json.dumps(body, separators=(',', ':')), flush=True)
                result = json.loads(sys.stdin.readline())
            raw = base64.b64decode(result['body'])
            self.send_response(result['status'])
            self.send_header('Content-Type', result['content_type'])
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        except (OSError, ValueError, KeyError):
            self.close_connection = True


server = ThreadingHTTPServer(('127.0.0.1', 8171), Handler)
print('READY', flush=True)
server.serve_forever()
