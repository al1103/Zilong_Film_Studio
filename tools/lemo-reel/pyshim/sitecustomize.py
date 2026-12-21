# Loaded by Python on start-up for the Lemo reel's prep steps (PYTHONPATH, render-shard.sh).
# Two things for public data hosts, nothing else: urllib requests get a plain user-agent (some
# hosts refuse urllib's default "Python-urllib" with HTTP 403), and an answer of "too many
# requests" or "busy" (429, 503) is tried again after a wait, as archive.org asks of CI runners.
# See docs/lemo-reel.md.
import time
import urllib.error
import urllib.request

_opener = urllib.request.build_opener()
_opener.addheaders = [('User-Agent', 'lemo-reel/1.0 (film demo asset fetch)')]
urllib.request.install_opener(_opener)

_urlopen = urllib.request.urlopen


def _retrying_urlopen(*args, **kwargs):
    for wait in (20, 60, 120, 240):
        try:
            return _urlopen(*args, **kwargs)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            after = e.headers.get('Retry-After', '') if e.headers else ''
            time.sleep(min(int(after), 300) if after.isdigit() else wait)
    return _urlopen(*args, **kwargs)


urllib.request.urlopen = _retrying_urlopen
