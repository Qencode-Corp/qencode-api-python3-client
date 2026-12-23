"""Runs the samples and the documentation code against the fake server."""
import contextlib
import glob
import io
import os
import re
import runpy
import sys
import tempfile
import unittest
from unittest import mock

import qencode3
from qencode3 import tools, tus_uploader
from tests.fake_server import FakeServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, 'sample-code')
# talk to a DRM vendor directly, or need a package that is not a dependency
NOT_RUN = ('doverunner_widevine.py', 'doverunner_license_token.py')
ARGUMENTS = {'doverunner_forensic_watermark.py': [
    '--qencode-api-key', 'k', '--wm-key', 'k', '--access-key', 'k', '--source', 'https://example.com/a.mp4']}


class TestSamples(unittest.TestCase):

    def run_file(self, path, argv=()):
        server = FakeServer()
        self.addCleanup(server.close)
        real_client = qencode3.client.Client
        real_upload = tus_uploader.upload

        def client(api_key, api_url=None, version=None):
            return real_client(api_key, api_url=server.url, version=version)

        def upload(file_path=None, **kwargs):
            return real_upload(file_path=__file__, **kwargs)

        with mock.patch.object(qencode3.client, 'Client', client), \
                mock.patch.object(tus_uploader, 'upload', upload), \
                mock.patch.object(tools, 'CENC_DRM_KEYGENERATOR_URI_TEMPLATE', server.url + '/cpix?k=%s&u=%s&p=%s'), \
                mock.patch.object(sys, 'argv', [path] + list(argv)), \
                mock.patch.object(sys, 'path', list(sys.path)), \
                contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(path, run_name='__main__')
        return server

    def test_sample_files(self):
        files = glob.glob(os.path.join(SAMPLES, '*.py')) + glob.glob(os.path.join(SAMPLES, 'drm', '*.py'))
        self.assertTrue(files)
        for path in files:
            name = os.path.basename(path)
            with self.subTest(name):
                if name in NOT_RUN:
                    with open(path, encoding='utf-8') as f:
                        compile(f.read(), name, 'exec')
                    continue
                server = self.run_file(path, ARGUMENTS.get(name, ()))
                self.assertIn('/v1/start_encode2', server.paths())

    def test_documentation(self):
        for name in ('README.md', 'docs/quickstart.md', 'docs/usage.md'):
            with open(os.path.join(ROOT, name), encoding='utf-8') as f:
                blocks = re.findall(r'^````\n(.*?)^````', f.read(), re.S | re.M)
            code = [b for b in blocks if 'import qencode3' in b]
            self.assertEqual(len(code), 1, name)
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                path = os.path.join(folder, 'example.py')
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(code[0])
                self.assertIn('/v1/start_encode2', self.run_file(path).paths())

    def test_readme_names_exist(self):
        with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as f:
            readme = f.read()
        for name in re.findall(r'\btask\.(\w+)\(', readme):
            self.assertTrue(hasattr(qencode3.task.Task, name), name)
        for names in re.findall(r'^from qencode3 import (.+)$', readme, re.M):
            for name in names.split(', '):
                self.assertTrue(hasattr(qencode3, name), name)


if __name__ == '__main__':
    unittest.main()
