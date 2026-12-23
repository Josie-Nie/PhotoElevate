"""Local PhotoElevate server. Keep one pair of frozen models per process."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
import sys
import hashlib
import json
from threading import Lock
from time import perf_counter
import traceback
from urllib.parse import parse_qs, urlsplit

from PIL import Image, ImageOps
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.photoelevate.pipeline import PhotoElevate, Edit
from src.photoelevate.suggestions import suggest
from src.photoelevate.clarity import enhance_clarity
from src.photoelevate.smart_crop import RATIOS
from src.photoelevate.protection import STYLES

WEB = ROOT / "web"
FILES = {"/": ("index.html", "text/html; charset=utf-8"),
         "/app.css": ("app.css", "text/css"),
         "/app.js": ("app.js", "text/javascript"),
         "/alpine.png": ("alpine.png", "image/png")}
MAX_BYTES = 48 * 1024**2
LOCK = Lock()


def settings(query):
    params = parse_qs(query, strict_parsing=True, max_num_fields=6)
    clarity = params.pop("clarity", ["original"])
    if clarity not in (["original"], ["enhanced"]):
        raise ValueError("Invalid clarity mode")
    style = params.pop("style", ["conservative"])[0]
    protect = params.pop("protect", ["1"])[0]
    if style not in (*STYLES, "recompose") or protect not in ("0", "1"):
        raise ValueError("Invalid crop policy")
    if set(params) != {"crop", "light", "strength"}:
        raise ValueError("Missing settings")
    ratio, light, strength = (params[k][0] for k in ("crop", "light", "strength"))
    if ratio not in ("off", "auto", *RATIOS) or light not in ("0", "1"):
        raise ValueError("Invalid options")
    value = int(strength)
    if not 0 <= value <= 100:
        raise ValueError("Invalid strength")
    return dict(smart_crop=ratio != "off", aspect_ratio=ratio if ratio != "off" else "auto",
                enhancement=light == "1", strength=value / 100,
                crop_style=style, protect=protect=="1", clarity=clarity[0])


def decode(data):
    with Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as im:
        if min(im.size) < 32 or max(im.size) > 12000 or im.width * im.height > 25_000_000:
            raise ValueError("Unsupported dimensions")
        rgb = ImageOps.exif_transpose(im).convert("RGB")
        rgb.info.clear()
        return rgb


def png(image):
    buf = BytesIO()
    image.save(buf, "PNG", compress_level=2)
    return buf.getvalue()


def focus_point(raw, size):
    if not raw:
        return None
    x,y = map(int, raw.split(","))
    if not (0 <= x < size[0] and 0 <= y < size[1]):
        raise ValueError("Point outside image")
    return x,y


def render_edit(server, image, data, options, headers):
    if not options["smart_crop"] or options["crop_style"] != "recompose":
        return server.models.process(image, **options), []
    point = focus_point(headers.get("X-Point"),image.size)
    index = int(headers.get("X-Choice","0"))
    ratio,protect = options["aspect_ratio"],options["protect"]
    # The server lock covers the one-entry cache. Store coordinates only.
    key = hashlib.sha256(data).digest(),ratio,protect,point
    if getattr(server,"choice_key",None) != key:
        server.choices = suggest(server.models.cropper,image,ratio,protect,point)
        server.choice_key = key
    boxes,note = server.choices
    if not 0 <= index < len(boxes):
        raise ValueError("Invalid selection")
    box = boxes[index]
    output = image.crop(box)
    if options["enhancement"]:
        output = server.models.enhancer.enhance(output,options["strength"])
    return Edit(output,box,note), boxes


class Editor(BaseHTTPRequestHandler):
    timeout = 60

    def reply(self, data, mime, status=200, **headers):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' blob:; "
                         "connect-src 'self'; frame-ancestors 'none'")
        for name, value in headers.items():
            self.send_header(name, str(value))
        self.end_headers()
        try:
            self.wfile.write(data)
        except ConnectionError:
            pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/sample.png":
            return self.reply(self.server.sample, "image/png")
        if path not in FILES:
            return self.send_error(404)
        name, mime = FILES[path]
        self.reply((WEB / name).read_bytes(), mime)

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path != "/edit":
            return self.send_error(404)
        origin = "http://127.0.0.1:" + str(self.server.server_port)
        if self.headers.get("Origin") != origin or self.headers.get("X-PhotoElevate") != "1":
            return self.send_error(403)
        try:
            options = settings(url.query)
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.reply(b"Invalid edit settings.", "text/plain", 400)
        if not 0 < size <= MAX_BYTES:
            return self.reply(b"Choose a file under 48 MiB.", "text/plain", 413)
        if not LOCK.acquire(timeout=30):
            return self.reply(b"Editor busy. Try again.", "text/plain", 503)
        try:
            try:
                data = self.rfile.read(size)
                image = decode(data)
            except (OSError, ValueError, Image.DecompressionBombError, SyntaxError):
                return self.reply(b"Use a valid 32 px to 25 MP JPEG, PNG or WebP.", "text/plain", 400)
            start = perf_counter()
            clarity = options.pop("clarity")
            try:
                result,boxes = render_edit(self.server,image,data,options,self.headers)
            except ValueError:
                return self.reply(b"Invalid selection. Pick a subject again.", "text/plain", 400)
            if clarity == "enhanced":
                result.image = enhance_clarity(result.image)
            elapsed = round(1000 * (perf_counter() - start))
            device = self.server.device if (options["smart_crop"] or
                     (options["enhancement"] and options["strength"])) else "CPU"
            print(device, clarity, options, result.box, elapsed, "ms", flush=True)
            self.reply(png(result.image), "image/png", **{
                "X-Device": device, "X-Time-Ms": elapsed,
                "X-Choices": json.dumps(boxes), "X-Decision": result.note, "X-Crop": ",".join(map(str, result.box))})
        except FileNotFoundError:
            self.reply(b"Run scripts/download_detector.py in PyCharm first.", "text/plain", 503)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            self.reply(b"GPU memory full. Try a smaller photo.", "text/plain", 503)
        except Exception:
            traceback.print_exc()
            self.reply(b"Processing failed. See PyCharm for details.", "text/plain", 500)
        finally:
            LOCK.release()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8000), Editor) as server:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        server.device = device.upper()
        print("Loading models on", torch.cuda.get_device_name() if device == "cuda" else "CPU", flush=True)
        server.models = PhotoElevate(device)
        # Compare matching frames on Home. The editor can also recompose the image.
        sample = decode((WEB / "alpine.png").read_bytes())
        server.sample = png(server.models.process(sample, smart_crop=False).image)
        print("PhotoElevate", server.device, "http://127.0.0.1:8000/", flush=True)
        server.serve_forever()
