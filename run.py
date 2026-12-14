"""Run this file in PyCharm (green triangle).

It starts a small local web server for this folder and opens the site in your browser.
The files in py/ are not meant to be run here: they run inside the browser through PyScript.
Stop the server with the red square in PyCharm.
"""
import functools
import http.server
import os
import socketserver
import subprocess
import sys
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))


class NoCache(http.server.SimpleHTTPRequestHandler):
    """Tell the browser to check for a newer file on every visit.
    Without this it may keep showing an old copy of the CSS or the Python files after they change."""

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


Handler = functools.partial(NoCache, directory=HERE)


class Server(socketserver.TCPServer):
    allow_reuse_address = True


# Its own ports, not 8000: the browser keeps files per address, so a site that once ran on 8000
# (such as the original task2c) could otherwise show its old files here.
for port in range(8200, 8211):          # use the first free port from 8200 to 8210
    try:
        server = Server(("127.0.0.1", port), Handler)
        break
    except OSError:
        continue
else:
    raise SystemExit("Ports 8200 to 8210 are all busy. Close other servers and try again.")

url = f"http://localhost:{port}/index.html"
print(f"The Casebook is running at {url}")
print("If no browser window opened, click the link above or paste it into Chrome.")
print("Stop it with the red square in PyCharm.")
opened = False
try:
    opened = webbrowser.open(url)
except Exception:
    pass
if not opened and sys.platform == "darwin":     # on a Mac, ask the system to open it
    subprocess.run(["open", url])
with server:
    server.serve_forever()
