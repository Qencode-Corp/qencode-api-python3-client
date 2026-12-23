"""Builds the package and installs it in an empty environment. Needs PyPI."""
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import venv

from tests.fake_server import FakeServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CHECK = """
import os, sys
import qencode3
from qencode3 import tus_uploader
assert qencode3.__file__.startswith(os.path.realpath(sys.prefix)), qencode3.__file__
first = qencode3.client('key', api_url=sys.argv[1])
second = qencode3.client('key', api_url=sys.argv[1])
assert first.access_token and second.access_token
"""


class TestInstall(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = os.path.realpath(folder.name)
        # build from a copy, so that no build files are left in the repository
        self.source = os.path.join(self.folder, 'source')
        shutil.copytree(ROOT, self.source, ignore=shutil.ignore_patterns(
            '.git', 'venv', '.venv', 'build', 'dist', '*.egg-info', '__pycache__'))

    def run_python(self, python, *args):
        environment = {k: v for k, v in os.environ.items() if not k.startswith(('PYTHON', 'PIP_'))}
        result = subprocess.run([python] + list(args), cwd=self.folder, env=environment,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(result.returncode, 0, result.stdout)

    def new_environment(self, name):
        path = os.path.join(self.folder, name)
        venv.create(path, with_pip=True)
        return os.path.join(path, 'Scripts' if os.name == 'nt' else 'bin', 'python')

    def install_and_check(self, name, package):
        python = self.new_environment(name)
        self.run_python(python, '-m', 'pip', 'install', package)
        server = FakeServer()
        self.addCleanup(server.close)
        self.run_python(python, '-c', CHECK, server.url)

    def test_wheel_and_source_package(self):
        builder = self.new_environment('builder')
        self.run_python(builder, '-m', 'pip', 'install', 'build')
        self.run_python(builder, '-m', 'build', '--outdir', 'dist', self.source)
        for pattern in ('*.whl', '*.tar.gz'):
            with self.subTest(pattern):
                package, = glob.glob(os.path.join(self.folder, 'dist', pattern))
                self.install_and_check('clean-' + pattern.strip('*.'), package)


if __name__ == '__main__':
    unittest.main()
