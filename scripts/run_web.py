"""Local PhotoElevate server. Keep one pair of frozen models per process."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
import sys
import hashlib
from threading import Lock
from time import perf_counter
import traceback
from urllib.parse import parse_qs, urlsplit

from PIL import Image, ImageOps
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.photoelevate.pipeline import PhotoElevate
from src.photoelevate.clarity import enhance_clarity
from src.photoelevate.adaptive import LOOKS, finish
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
    params = parse_qs(query, strict_parsing=True, max_num_fields=7, keep_blank_values=True)
    if any(len(values)!=1 for values in params.values()):
        raise ValueError("Repeated option")
    look = params.pop("look", ["natural"])
    if len(look)!=1 or look[0] not in LOOKS:
        raise ValueError("Invalid photo style")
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
                crop_style=style, protect=protect=="1", clarity=clarity[0], look=look[0])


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


def manual_box(raw, size):
    x,y,r,b = map(int, raw.split(","))
    if not (0 <= x < r <= size[0] and 0 <= y < b <= size[1]
            and min(r-x,b-y) >= 8):
        raise ValueError("Invalid crop bounds")
    return x,y,r,b


def edit(server, data, image, options):
    """Called under LOCK. Retain only the last crop coordinates, never the photo."""
    if not options["smart_crop"]:
        return server.models.process(image, **options)
    key = (hashlib.sha256(data).digest(), options["aspect_ratio"],
           options["crop_style"], options["protect"])
    cached = getattr(server, "crop_cache", None)
    if cached and cached[0] == key:
        _,box,note = cached
        result = server.models.process(image.crop(box), **dict(options, smart_crop=False))
        result.box, result.note = box,note
        return result
    result = server.models.process(image, **options)
    server.crop_cache = key,result.box,result.note
    return result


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
        try:
            self.end_headers()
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
                if len(data)!=size:
                    raise ValueError("Incomplete photo")
                image = decode(data)
            except (OSError, ValueError, Image.DecompressionBombError, SyntaxError):
                return self.reply(b"Use a valid 32 px to 25 MP JPEG, PNG or WebP.", "text/plain", 400)
            start = perf_counter()
            look = options.pop("look")
            clarity = options.pop("clarity")
            manual = self.headers.get("X-Manual-Crop")
            if manual is not None:
                try:
                    box = manual_box(manual, image.size)
                except ValueError:
                    return self.reply(b"Invalid crop bounds.", "text/plain", 400)
                options["smart_crop"] = False
                image = image.crop(box)
            result = edit(self.server,data,image,options)
            if manual is not None:
                result.box = box
                result.note = "Manual crop"
            if options["enhancement"] and options["strength"]:
                result.image = finish(result.image, options["strength"], detail=clarity!="enhanced", look=look)
            if clarity == "enhanced":
                result.image = enhance_clarity(result.image)
            elapsed = round(1000 * (perf_counter() - start))
            device = self.server.device if (options["smart_crop"] or
                     (options["enhancement"] and options["strength"])) else "CPU"
            print(device, look, clarity, options, result.box, elapsed, "ms", flush=True)
            self.reply(png(result.image), "image/png", **{
                "X-Device": device, "X-Time-Ms": elapsed,
                "X-Decision": result.note, "X-Crop": ",".join(map(str, result.box))})
        except (TimeoutError, ConnectionError):
            return
        except MemoryError:
            self.reply(b"Not enough memory. Try a smaller photo.", "text/plain", 503)
        except FileNotFoundError:
            self.reply(b"AI Recompose needs scripts/download_detector.py. Try Smart Crop.", "text/plain", 503)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            self.reply(b"GPU memory full. Try a smaller photo.", "text/plain", 503)
        except Exception:
            traceback.print_exc()
            self.reply(b"Processing failed. See the server log for details.", "text/plain", 500)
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
        server.sample = png(finish(server.models.process(sample, smart_crop=False).image))
        print("PhotoElevate", server.device, "http://127.0.0.1:8000/", flush=True)
        server.serve_forever()
