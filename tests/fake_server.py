"""A small local stand-in for the API, the upload endpoint and the key server."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

TASK_TOKEN = 'fake-task-token'

CPIX = """<?xml version="1.0" encoding="utf-8"?>
<cpix:CPIX xmlns:cpix="urn:dashif:org:cpix" xmlns:pskc="urn:ietf:params:xml:ns:keyprov:pskc">
  <cpix:ContentKeyList>
    <cpix:ContentKey kid="00112233-4455-6677-8899-aabbccddeeff" explicitIV="EBESExQVFhcYGRobHB0eHw==">
      <cpix:Data><pskc:Secret><pskc:PlainValue>AAECAwQFBgcICQoLDA0ODw==</pskc:PlainValue></pskc:Secret></cpix:Data>
    </cpix:ContentKey>
  </cpix:ContentKeyList>
  <cpix:DRMSystemList>
    <cpix:DRMSystem><cpix:PSSH>ZmFrZS1wc3No</cpix:PSSH></cpix:DRMSystem>
  </cpix:DRMSystemList>
</cpix:CPIX>"""


class Handler(BaseHTTPRequestHandler):

    def log_message(self, *args):
        pass

    def _reply(self, body=b'', status=200, headers=None):
        self.send_response(status)
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def _handle(self):
        fake = self.server.fake
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        url = urlsplit(self.path)
        fake.requests.append(dict(
            method=self.command, path=url.path, body=body,
            query=parse_qs(url.query), agent=self.headers.get('User-Agent')))

        if url.path.startswith('/upload/'):
            return self._upload(fake, body)
        if url.path == '/cpix':
            return self._reply(CPIX.encode())
        if url.path == '/result.json':
            return self._reply(b'{"streams": []}')

        name = url.path.rsplit('/', 1)[-1]
        # like the real API, only the exact path is served
        if url.path != '/v1/' + name or name not in fake.replies:
            return self._reply(status=404)
        self._reply(json.dumps(fake.replies[name]).encode())

    do_GET = do_POST = do_HEAD = do_PATCH = _handle

    def _upload(self, fake, body):
        if self.command == 'POST':
            return self._reply(status=201, headers={'Location': fake.url + '/upload/file-id'})
        if self.command == 'PATCH':
            if int(self.headers['Upload-Offset']) != len(fake.uploaded):
                return self._reply(status=409)
            fake.uploaded += body
            fake.chunks.append(len(body))
        self._reply(status=204, headers={'Upload-Offset': str(len(fake.uploaded))})


class FakeServer(object):

    def __init__(self):
        self.requests = []
        self.uploaded = b''
        self.chunks = []
        self._httpd = HTTPServer(('127.0.0.1', 0), Handler)
        self._httpd.fake = self
        self.url = 'http://127.0.0.1:{0}'.format(self._httpd.server_port)
        completed = dict(error=0, status='completed', percent=100, audios=[],
                         videos=[dict(url=self.url + '/result.json')])
        self.replies = dict(
            access_token=dict(error=0, token='fake-access-token', expire='2030-01-01 00:00:00'),
            create_task=dict(error=0, task_token=TASK_TOKEN, upload_url=self.url + '/upload'),
            start_encode2=dict(error=0, status_url=self.url + '/v1/node_status'),
            status=dict(error=0, statuses={TASK_TOKEN: dict(completed, served_by='main')}),
            node_status=dict(error=0, statuses={TASK_TOKEN: dict(completed, served_by='node')}),
        )
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def paths(self):
        return [r['path'] for r in self.requests]

    def close(self):
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join()
