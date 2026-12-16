"""Run this file in PyCharm (green triangle).

It starts a small local web server for this folder and opens the site in your browser.
It also answers the site's AI helper with the OpenAI key on this computer (OPENAI_API_KEY, the
same as mp1.py), so the key never reaches the web page. See local_ai.py.
The files in py/ are not meant to be run here: they run inside the browser through PyScript.
Stop the server with the red square in PyCharm.

Options: --port 8767 to use one fixed port, --no-browser to not open a browser window.
"""
import functools
import http.server
import json
import os
import socketserver
import subprocess
import sys
import webbrowser

import local_ai

sys.stdout.reconfigure(line_buffering=True)     # show each message in PyCharm as soon as it is printed
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = local_ai.load_key()


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serves the site's files, plus /ai/status and /ai for the AI helper."""

    def end_headers(self):
        # Tell the browser to check for a newer file on every visit. Without this it may keep
        # showing an old copy of the CSS or the Python files after they change.
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    # Python's server prints every request in red (PyCharm shows its error stream in red), which
    # looks like an error when it is not. Print only files the site asked for and did not find.
    def log_request(self, code="-", size="-"):
        if str(code).isdigit() and int(code) == 404 and not self.path.startswith("/favicon.ico"):
            print(f"Not found: {self.path}")

    def log_message(self, format, *args):
        pass

    def _send_json(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _from_this_site(self):
        # Only this site's own page may use the key: another website open in the browser could
        # otherwise send requests to this server and spend the key's credit.
        port = self.server.server_address[1]
        ours = {f"localhost:{port}", f"127.0.0.1:{port}"}
        origin = self.headers.get("Origin")
        return (self.headers.get("Host") in ours and (origin is None or origin in {f"http://{h}" for h in ours})
                and self.headers.get("Content-Type", "").startswith("application/json"))

    def do_GET(self):
        if self.path.split("?")[0] == "/ai/status":
            self._send_json(200, {"local": bool(KEY), "model": local_ai.MODEL})
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != "/ai":
            self._send_json(404, {"error": "Not found."})
            return
        if not self._from_this_site():
            self._send_json(403, {"error": "Only the Casebook page on this computer can use the AI helper."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(size)) if 0 < size <= 200_000 else None
        except (ValueError, json.JSONDecodeError):
            body = None
        if not isinstance(body, dict):
            self._send_json(400, {"error": "The request was not readable."})
            return
        self._send_json(*local_ai.answer(body, KEY))


class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True               # an AI answer takes a few seconds; keep serving pages meanwhile
    request_queue_size = 64             # the page asks for all its Python files at once; 5 (the default) drops some

    def handle_error(self, request, client_address):
        # Opening another page while one is still loading makes the browser drop the files it no
        # longer needs. That is normal, so it is not printed as a long error.
        if isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            return
        super().handle_error(request, client_address)


def option(name):
    return name in sys.argv[1:]


if option("--port"):
    ports = [int(sys.argv[sys.argv.index("--port") + 1])]
else:
    # Its own ports, not 8000: the browser keeps files per address, so a site that once ran on 8000
    # (such as the original task2c) could otherwise show its old files here.
    ports = range(8200, 8211)          # use the first free port from 8200 to 8210
for port in ports:
    try:
        server = Server(("127.0.0.1", port), functools.partial(Handler, directory=HERE))
        break
    except OSError:
        continue
else:
    raise SystemExit(f"Ports {ports[0]} to {ports[-1]} are all busy. Close other servers and try again.")

url = f"http://localhost:{port}/index.html"
print(f"The Casebook is running at {url}")
if KEY:
    print(f"AI helper: using the OpenAI key on this computer (model {local_ai.MODEL}).")
else:
    print("AI helper: no OPENAI_API_KEY found on this computer, so the site will ask for a team key in Settings.")
print("If no browser window opened, click the link above or paste it into Chrome.")
print("Stop it with the red square in PyCharm.")
if not option("--no-browser"):
    opened = False
    try:
        opened = webbrowser.open(url)
    except Exception:
        pass
    if not opened and sys.platform == "darwin":     # on a Mac, ask the system to open it
        subprocess.run(["open", url])
with server:
    server.serve_forever()
