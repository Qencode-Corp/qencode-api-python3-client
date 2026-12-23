from types import ModuleType

from . _version import __version__
from . exeptions import QencodeClientException, QencodeTaskException
from . import client, custom_params

# client and custom_params are both submodules and functions of this package.
# Python keeps only one object under each name, so the submodules are made
# callable: qencode3.client(API_KEY) and qencode3.client.Client both work.

class _ClientModule(ModuleType):
  def __call__(self, api_key, api_url=None, version=None, **kwargs):
    return self.Client(api_key, api_url=api_url, version=version, **kwargs)

class _CustomParamsModule(ModuleType):
  def __call__(self):
    return self.CustomTranscodingParams()

client.__class__ = _ClientModule
custom_params.__class__ = _CustomParamsModule

def format():
  from . custom_params import Format
  return Format()

def destination():
  from . custom_params import Destination
  return Destination()

def stream():
  from . custom_params import Stream
  return Stream()

def x264_video_codec():
  from . custom_params import Libx264_VideoCodecParameters
  return Libx264_VideoCodecParameters()

def x265_video_codec():
  from . custom_params import Libx265_VideoCodecParameters
  return Libx265_VideoCodecParameters()

from . tools import generate_aws_signed_url, fps_drm, cenc_drm



__status__ = "Production/Stable"
__author__ = "Qencode"



