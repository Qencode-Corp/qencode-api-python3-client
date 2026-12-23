import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import qencode3
from qencode3 import tools, tus_uploader
from tests.fake_server import TASK_TOKEN, FakeServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUERY = '{"query": {"source": "https://example.com/a.mp4", "format": [{"output": "mp4"}]}}'


class ServerTestCase(unittest.TestCase):

    def setUp(self):
        self.server = FakeServer()
        self.addCleanup(self.server.close)

    def assert_all_requests_named(self):
        self.assertTrue(self.server.requests)
        for request in self.server.requests:
            self.assertEqual(request['agent'], 'Qencode Python API SDK ' + qencode3.__version__, request)


class TestImports(unittest.TestCase):
    """Each case needs a fresh interpreter: the old fault depended on import order."""

    def run_code(self, code):
        code = ("from tests.fake_server import FakeServer\n"
                "url = FakeServer().url\n" + code)
        result = subprocess.run([sys.executable, '-c', code], cwd=ROOT,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_client_can_be_created_twice(self):
        self.run_code("import qencode3\n"
                      "a = qencode3.client('key', api_url=url)\n"
                      "b = qencode3.client('key', url, 'v1')\n"
                      "assert a.access_token and b.access_token and a is not b\n")

    def test_custom_params_after_client(self):
        self.run_code("import qencode3\n"
                      "qencode3.client('key', api_url=url)\n"
                      "qencode3.custom_params().source = 'a'\n"
                      "qencode3.custom_params().source = 'b'\n")

    def test_function_import(self):
        self.run_code("from qencode3 import client, custom_params\n"
                      "client('key', api_url=url); client('key', api_url=url)\n"
                      "custom_params(); custom_params()\n")

    def test_class_import(self):
        self.run_code("from qencode3.client import Client\n"
                      "from qencode3.custom_params import CustomTranscodingParams, Format\n"
                      "import qencode3\n"
                      "assert isinstance(qencode3.client('key', api_url=url), Client)\n"
                      "assert isinstance(qencode3.custom_params(), CustomTranscodingParams)\n")

    def test_module_import(self):
        self.run_code("import qencode3.client, qencode3.custom_params\n"
                      "import qencode3.client as c\n"
                      "assert c.Client('key', api_url=url).access_token\n"
                      "assert isinstance(qencode3.client('key', api_url=url), qencode3.client.Client)\n"
                      "qencode3.custom_params.Format()\n")


class TestTask(ServerTestCase):

    def start_task(self, api_url):
        client = qencode3.client('key', api_url=api_url)
        self.assertIsNone(client.error)
        task = client.create_task()
        task.custom_start(QUERY)
        self.assertIsNone(task.error)
        return task

    def test_main_status_asks_the_main_server(self):
        for api_url in (self.server.url, self.server.url + '/'):
            task = self.start_task(api_url)
            self.assertEqual(task.main_status()['served_by'], 'main')
            self.assertEqual(self.server.paths()[-1], '/v1/status')
            # and does not change where status() asks
            self.assertEqual(task.status()['served_by'], 'node')

    def test_status_falls_back_to_the_main_server(self):
        self.server.replies['node_status'] = dict(error=0, statuses={})
        task = self.start_task(self.server.url + '/')
        self.assertEqual(task.status()['served_by'], 'main')
        self.assertEqual(self.server.paths()[-2:], ['/v1/node_status', '/v1/status'])

    def test_main_status_errors(self):
        task = self.start_task(self.server.url)
        self.server.replies['status'] = dict(error=0, statuses=[])
        self.assertTrue(task.main_status()['error'])
        self.server.replies['status'] = dict(error=1, message='Internal')
        self.assertEqual(task.main_status()['message'], 'Internal')
        self.server.replies['status'] = dict(error=13)
        self.assertRaises(ValueError, task.main_status)

    def test_user_agent_on_api_and_metadata_requests(self):
        client = qencode3.client('key', api_url=self.server.url)
        self.assertEqual(client.get_metadata('https://example.com/a.mp4'), b'{"streams": []}')
        self.assertIn('/result.json', self.server.paths())
        self.assert_all_requests_named()


class TestUpload(ServerTestCase):

    def upload(self, content, **kwargs):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'video.mp4')
            with open(path, 'wb') as f:
                f.write(content)
            result = tus_uploader.upload(file_path=path, url=self.server.url + '/upload/' + TASK_TOKEN, **kwargs)
        self.assertEqual((result.status, result.error, result.url), ('Ok', '', 'tus:file-id'))
        self.assertEqual(self.server.uploaded, content)
        self.assert_all_requests_named()

    def test_chunks_and_log_func(self):
        messages = []
        self.upload(b'x' * 2500, chunk_size=1000, log_func=messages.append)
        self.assertEqual(self.server.chunks, [1000, 1000, 500])
        self.assertEqual(messages, ['1000 bytes uploaded ...', '2000 bytes uploaded ...', '2500 bytes uploaded ...'])

    def test_chunks_without_log_func(self):
        self.upload(b'x' * 2500, chunk_size=1000)
        self.assertEqual(self.server.chunks, [1000, 1000, 500])

    def test_default_arguments(self):
        self.upload(b'x' * 2500)
        self.assertEqual(self.server.chunks, [2500])

    def test_empty_file_with_log_func(self):
        self.upload(b'', log_func=self.fail)


class TestEzdrm(ServerTestCase):
    """The reply is a made-up CPIX document, not one recorded from EZDRM."""

    def call(self, function, template_name, **kwargs):
        template = self.server.url + '/cpix?k=%s&u=%s&p=%s'
        with mock.patch.object(tools, template_name, template):
            result = function('user@example.com', 'p&ss#1', **kwargs)
        self.assertEqual(self.server.requests[-1]['query']['u'], ['user@example.com'])
        self.assertEqual(self.server.requests[-1]['query']['p'], ['p&ss#1'])
        self.assert_all_requests_named()
        return result

    def test_fps_drm(self):
        data, payload = self.call(qencode3.fps_drm, 'FPS_DRM_KEYGENERATOR_URI_TEMPLATE', uid='asset')
        self.assertEqual(data, dict(
            key='000102030405060708090a0b0c0d0e0f', iv='101112131415161718191a1b1c1d1e1f',
            key_url='skd://fps.ezdrm.com/;00112233-4455-6677-8899-aabbccddeeff'))
        self.assertEqual(payload, dict(AssetID='asset'))

    def test_cenc_drm(self):
        data, payload = self.call(qencode3.cenc_drm, 'CENC_DRM_KEYGENERATOR_URI_TEMPLATE')
        self.assertEqual(data, dict(
            key='000102030405060708090a0b0c0d0e0f', key_id='00112233445566778899aabbccddeeff',
            pssh='ZmFrZS1wc3No', key_url='skd://fps.ezdrm.com/;00112233-4455-6677-8899-aabbccddeeff'))
        self.assertTrue(payload['AssetID'])


if __name__ == '__main__':
    unittest.main()
