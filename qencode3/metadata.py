from . task import *
from qencode3 import QencodeTaskException
import urllib.request as urllib2
from . _version import USER_AGENT

class Metadata(Task):

    def get(self, uri):
        params = """
            {"query": {
              "source": "%s",
              "format": [ {"output": "metadata", "metadata_version": "4.1.5"} ]
              }
            }
            """ % uri
        self.custom_start(params)
        while True:
            status = self.status()
            if status['error'] or status['status'] == 'completed':
                break
            time.sleep(5)

        if self.error:
            raise QencodeTaskException(self.message)

        url = None
        if len(status['videos']) > 0:
            url = status['videos'][0]['url']
        elif len(status['audios']) > 0:
            url = status['audios'][0]['url']

        if url is None:
            raise QencodeTaskException('No metadata URL found in status response')

        request = urllib2.Request(url, headers={'User-Agent': USER_AGENT})
        data = urllib2.urlopen(request).read()

        return data


