from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse
import mimetypes
import pathlib

import plotter

HISTORY_PATH = "results/history.csv"
RESULTS_PATH = "results/output/"
OUTPUT_PATH = "results/plot.png"

RESULTS_DIR = pathlib.Path("results/").resolve()

class Serv(BaseHTTPRequestHandler):

    def _send_file(self, path: pathlib.Path):
        try:
            body = path.read_bytes()
        except OSError:
            return self._send_error(404)
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, code):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Not found" if code == 404 else b"Error")

    def do_GET(self):
        route = unquote(urlparse(self.path).path)

        # Plot is created on recieving a request to the web server

        try:

            plotter.plot_image(HISTORY_PATH, RESULTS_PATH, OUTPUT_PATH)

        except Exception as error:

            print(f"Failed to plot data: {error}")

        if route == "/":
            return self._send_file(pathlib.Path("server.html").resolve())

        if route.startswith("/results/"):
            target = (RESULTS_DIR / route[len("/results/"):]).resolve()
            # refuse anything that escapes /results (e.g. ../../etc/passwd)
            if RESULTS_DIR in target.parents and target.is_file():
                return self._send_file(target)

        self._send_error(404)


print("Serving on 0.0.0.0:5000", flush=True)
ThreadingHTTPServer(("0.0.0.0", 5000), Serv).serve_forever()