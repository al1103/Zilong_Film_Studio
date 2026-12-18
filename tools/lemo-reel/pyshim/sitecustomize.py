# Loaded by Python on start-up for the Lemo reel's prep steps (PYTHONPATH, render-shard.sh).
# Some public data hosts refuse urllib's default "Python-urllib" agent with HTTP 403; this gives
# every urllib request a plain agent instead. Nothing else changes. See docs/lemo-reel.md.
import urllib.request

_opener = urllib.request.build_opener()
_opener.addheaders = [('User-Agent', 'lemo-reel/1.0 (film demo asset fetch)')]
urllib.request.install_opener(_opener)
