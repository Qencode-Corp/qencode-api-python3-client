import sys
from tusclient import client
from . utils import get_tus_from_url
from . _version import USER_AGENT

class UploadStatus(object):
  def __init__(self, error = None, url= None, status= None):
    self.url = url
    self.error = error
    self.status = status


def upload(file_path=None, url=None, chunk_size=None, log_func=None):
    """
        Returns upload status and url using tus protocol

        :fileUrl:

        Url address where to upload the file

        :Args:
            see tusclient.uploader.Uploader for required and optional arguments.
            log_func: called with a text message after each uploaded chunk.
    """
    try:
        my_client = client.TusClient(url=url, headers={'User-Agent': USER_AGENT})
        options = dict(chunk_size=chunk_size) if chunk_size else {}
        uploader = my_client.uploader(file_path=file_path, **options)
        # tuspy 1.x has no log_func, so progress is reported from here
        while log_func and uploader.offset < uploader.stop_at:
            uploader.upload_chunk()
            log_func('{} bytes uploaded ...'.format(uploader.offset))
        # does the whole upload when log_func is not set; also handles empty files
        uploader.upload()
        url_storage = uploader.url
        tus_url = get_tus_from_url(url_storage)
        return UploadStatus(url=tus_url, status='Ok', error='')
    except:
       print('Error uploading file to ' + url)
       raise