"""Serve the offline PhotoElevate preview on loopback only."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

WEB = Path(__file__).resolve().parents[1] / "web"
FILES = {"/": ("index.html", "text/html; charset=utf-8"),
         "/app.css": ("app.css", "text/css"),
         "/app.js": ("app.js", "text/javascript"),
         "/alpine.png": ("alpine.png", "image/png")}


class Preview(BaseHTTPRequestHandler):
    def do_GET(self):
        item = FILES.get(urlsplit(self.path).path)
        if not item:
            self.send_error(404)
            return
        name, mime = item
        data = (WEB / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' blob:; connect-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8000), Preview) as server:
        print("PhotoElevate   http://127.0.0.1:8000/", flush=True)
        server.serve_forever()
