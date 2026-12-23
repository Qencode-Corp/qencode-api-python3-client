"""A setuptools based setup module.
"""

from setuptools import setup
from os import path

here = path.abspath(path.dirname(__file__))


with open(path.join(here, 'LONG_DESCRIPTION.md'), encoding='utf-8') as f:
    long_description = f.read()

version = {}
with open(path.join(here, 'qencode3', '_version.py'), encoding='utf-8') as f:
    exec(f.read(), version)


setup(
    name='qencode3',
    version=version['__version__'],
    description="Qencode client library to easily setup a working solution using Python v3.x.",
    long_description=long_description,
    long_description_content_type='text/markdown',
    url='https://github.com/qencode-dev/qencode-api-python3-client',
    # url=here,
    author='Qencode Developer',
    author_email='team@qencode.com',
    license='proprietary',
    classifiers=[
        'Development Status :: 5 - Production/Stable',
        'Intended Audience :: Developers',
        'Topic :: Software Development :: Build Tools',
        'License :: Other/Proprietary License',
        'Programming Language :: Python :: 3'
    ],
    keywords='qencode3, qencode.com, cloud.qencode.com',
    packages=['qencode3'],
    python_requires='>=3.9',
    install_requires=[
        'requests>=2.28.0',
        'tuspy>=1.0.3',
    ]
)
