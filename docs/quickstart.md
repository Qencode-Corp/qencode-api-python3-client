## Installation

**install sdk libraries from github**

````
cd your-workspace-folder
git clone https://github.com/Qencode-Corp/qencode-api-python3-client
cd qencode-api-python3-client
pip install .
````

**Usage**

````
import qencode3

API_KEY = "your-api-key"

params = """
{"query": {
  "source": "https://nyc3.s3.qencode.com/qencode/bbb_30s.mp4",
  "format": [
    {
      "output": "mp4",
      "size": "320x240",
      "video_codec": "libx264"
    }
  ]
  }
}
"""

client = qencode3.client(API_KEY)

task = client.create_task()
task.custom_start(params)


````


**Documentation**

Documentation is available at <https://docs.qencode.com>