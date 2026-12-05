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
Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=HERE)


class Server(socketserver.TCPServer):
    allow_reuse_address = True


for port in range(8000, 8011):          # use the first free port from 8000 to 8010
    try:
        server = Server(("127.0.0.1", port), Handler)
        break
    except OSError:
        continue
else:
    raise SystemExit("Ports 8000 to 8010 are all busy. Close other servers and try again.")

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
