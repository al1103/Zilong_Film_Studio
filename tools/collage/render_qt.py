#!/usr/bin/env python3
"""Frames with QtWebEngine (Chromium), for machines with no Chrome for Playwright.
  xvfb-run python3 tools/collage/render_qt.py WEB_DIR OUT_DIR seq FROM TO | still "t t .."
Env: FPS, SCALE, SAMPLES, STEP, OFF. Needs PyQt6 with QtWebEngine."""
import base64
import functools
import http.server
import os
import sys
import threading

os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--no-sandbox --ignore-gpu-blocklist --enable-unsafe-swiftshader')
from PyQt6.QtCore import QTimer, QUrl
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication

web, out, mode = sys.argv[1:4]
E = os.environ
FPS, SCALE, N = int(E.get('FPS', 30)), float(E.get('SCALE', 1)), int(E.get('SAMPLES', 12))
W, H = round(1080 * SCALE / 2) * 2, round(1920 * SCALE / 2) * 2
if mode == 'still':
    jobs = [(float(t), 't%06.2f' % float(t)) for t in sys.argv[4].split()]
else:
    a, b = float(sys.argv[4]), float(sys.argv[5])
    jobs = [(f / FPS, 'f%05d' % f) for f in range(round(a * FPS), round(b * FPS))][int(E.get('OFF', 0))::int(E.get('STEP', 1))]
os.makedirs(out, exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=web))
threading.Thread(target=server.serve_forever, daemon=True).start()


class Page(QWebEnginePage):
    def javaScriptConsoleMessage(self, level, message, line, source):
        if 'GPU stall' not in message:
            print('[page]', message[:300], file=sys.stderr, flush=True)


app = QApplication(sys.argv[:1])
view = QWebEngineView()
page = Page(view)
view.setPage(page)
view.resize(400, 400)
view.show()
done, tries = 0, 0


def draw():
    if done >= len(jobs):
        app.quit()
        return
    t, name = jobs[done]

    def got(url):
        global done
        if not url:
            app.exit(1)
            return
        with open(f'{out}/{name}.jpg', 'wb') as fh:
            fh.write(base64.b64decode(url.split(',', 1)[1]))
        done += 1
        QTimer.singleShot(0, draw)

    page.runJavaScript(f"window.renderAt({t});document.querySelector('canvas').toDataURL('image/jpeg',.95)", got)


def wait():
    def check(ready):
        global tries
        tries += 1
        if ready:
            draw()
        elif tries > 600:
            print('[collage] scene never ready (see the page messages)', file=sys.stderr)
            app.exit(1)
        else:
            QTimer.singleShot(500, wait)

    page.runJavaScript('!!window.ready', check)


page.load(QUrl(f'http://127.0.0.1:{server.server_port}/index.html?n={N}&w={W}&h={H}&fps={FPS}'))
wait()
sys.exit(app.exec())
