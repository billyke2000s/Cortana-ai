"""A tiny stand-in for OpenJarvis's server (`jarvis serve`): /health, /v1/info, streaming /v1/chat/completions (SSE,
like its agent stream: role chunk, content chunks, finish chunk, [DONE]), the approval queue, and the live agent
events WebSocket (/v1/agents/events): when TOOLS is set, each chat first announces those tools as tool_call_start events
and then answers all at once, like the real agent stream."""
import base64
import hashlib
import json
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REQUESTS = []          # chat bodies, newest last
HEADERS = []           # request headers of chat calls
APPROVALS = {}         # id -> {'status', ...}
REPLY = "Done, Chief. I checked your inbox: two new emails, nothing urgent."
TOOLS = []             # e.g. [('App', {'name': 'notepad'})]: announced on the events feed before the reply
EVENTS = True          # False: no events feed (like a server without it)
SOCKETS = []           # open events connections


def frame(event):
    data = json.dumps(event).encode()
    head = bytes([0x81]) + (bytes([len(data)]) if len(data) < 126 else bytes([126]) + struct.pack('>H', len(data)))
    return head + data


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, value, status=200):
        data = json.dumps(value).encode()
        self.send_response(status);self.send_header('Content-Type', 'application/json');self.send_header('Content-Length', str(len(data)))
        self.end_headers();self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith('/v1/agents/events') and EVENTS and self.headers.get('Upgrade', '').lower() == 'websocket':
            accept = base64.b64encode(hashlib.sha1((self.headers['Sec-WebSocket-Key'] + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
            self.wfile.write(f'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n'.encode())
            self.wfile.flush();SOCKETS.append(self.connection)
            try:
                while self.connection.recv(1024):   # until the client closes
                    pass
            except OSError:
                pass
            finally:
                if self.connection in SOCKETS:SOCKETS.remove(self.connection)
                self.close_connection = True
            return
        if self.path == '/health':
            return self.send({'status': 'ok'})
        if self.path == '/v1/info':
            return self.send({'model': 'qwen3.5:9b', 'agent': 'orchestrator', 'engine': 'ollama'})
        if self.path == '/v1/approvals/pending':
            acts = [{'id': k, 'action_type': 'send_email', 'description': v['description'], 'payload': {'to': 'boss@example.com'},
                     'status': 'pending'} for k, v in APPROVALS.items() if v['status'] == 'pending']
            return self.send({'actions': acts, 'count': len(acts)})
        self.send({'detail': 'Not found'}, 404)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
        if self.path == '/v1/chat/completions':
            REQUESTS.append(body);HEADERS.append(dict(self.headers))
            self.send_response(200);self.send_header('Content-Type', 'text/event-stream');self.end_headers()
            self.wfile.write(f'data: {json.dumps({"choices": [{"delta": {"role": "assistant"}}]})}\n\n'.encode());self.wfile.flush()
            for name, args in TOOLS:   # the agent's tool loop runs before any text comes back
                for sock in list(SOCKETS):
                    try:sock.sendall(frame({'type': 'tool_call_start', 'timestamp': time.time(), 'data': {'tool': name, 'arguments': args, 'agent': 'orchestrator'}}))
                    except OSError:pass
                time.sleep(0.15)
            chunks = [{'choices': [{'delta': {'content': w + ' '}}]} for w in REPLY.split()] + \
                     [{'choices': [{'delta': {}, 'finish_reason': 'stop'}], 'usage': {}}]
            for c in chunks:
                self.wfile.write(f'data: {json.dumps(c)}\n\n'.encode());self.wfile.flush()
            self.wfile.write(b'data: [DONE]\n\n');return
        for verb in ('approve', 'deny'):
            prefix = '/v1/approvals/'
            if self.path.startswith(prefix) and self.path.endswith('/' + verb):
                aid = self.path[len(prefix):-len(verb) - 1]
                if aid not in APPROVALS:
                    return self.send({'detail': 'Action not found'}, 404)
                APPROVALS[aid]['status'] = verb + ('d' if verb == 'approve' else 'ied')
                return self.send({'status': APPROVALS[aid]['status'], 'id': aid})
        self.send({'detail': 'Not found'}, 404)


def start():
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
