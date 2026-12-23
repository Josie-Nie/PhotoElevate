"""Loopback handler tests with model failures injected, independent of checkpoints."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from io import BytesIO
from threading import Thread
import unittest
from unittest.mock import Mock

from PIL import Image
import torch
from scripts.run_web import Editor, ThreadingHTTPServer, decode, png
from src.photoelevate.pipeline import Edit


class Quiet(Editor):
    def log_message(self,*args):
        pass


def fake(image, **options):
    if options["smart_crop"]:
        box = (1,2,30,32)
        return Edit(image.crop(box),box)
    return Edit(image,(0,0,*image.size))


class Stability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1",0),Quiet)
        cls.server.models = Mock()
        cls.server.device = "CPU"
        Thread(target=cls.server.serve_forever,daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.server.crop_cache = None
        self.server.models.process = Mock(side_effect=fake)
        self.photo = png(Image.new("RGB",(48,48),"navy"))

    def send(self, data=None, extra="", headers=None):
        port = self.server.server_port
        client = HTTPConnection("127.0.0.1",port,timeout=10)
        head = {"Origin":f"http://127.0.0.1:{port}","X-PhotoElevate":"1"}
        head.update(headers or {})
        try:
            client.request("POST","/edit?light=0&strength=80&crop=auto"+extra,
                           self.photo if data is None else data,head)
            response = client.getresponse()
            return response.status,response.read()
        finally:
            client.close()

    def test_bad_inputs_and_recovery(self):
        for data in (b"not a photo", self.photo[:16],png(Image.new("RGB",(16,64)))):
            self.assertEqual(self.send(data)[0],400)
        self.assertEqual(self.send(b"")[0],413)
        self.assertEqual(self.send(extra="&light=1")[0],400)
        self.assertEqual(self.send(headers={"Origin":"null"})[0],403)
        self.assertEqual(self.send(headers={"X-Manual-Crop":"0,0,200,200"})[0],400)
        self.assertEqual(self.send()[0],200)

    def test_simulated_failures(self):
        for error in (FileNotFoundError(), MemoryError(), torch.cuda.OutOfMemoryError()):
            self.server.models.process.side_effect = error
            self.assertEqual(self.send()[0],503)
        self.server.models.process.side_effect = fake
        self.assertEqual(self.send()[0],200)

    def test_cache_keys(self):
        self.send()
        self.send(extra="&look=night")
        self.send(extra="&protect=0")
        self.send(extra="&style=bold")
        self.send(png(Image.new("RGB",(48,48),"red")),extra="&style=bold")
        calls = self.server.models.process.call_args_list
        self.assertEqual([c.kwargs["smart_crop"] for c in calls],[True,False,True,True,True])

    def test_concurrent(self):
        def check(i):
            rgb = (i*7,100,80)
            status,data = self.send(png(Image.new("RGB",(48,48),rgb)))
            self.assertEqual(status,200)
            self.assertEqual(decode_pixel(data),rgb)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(check,range(24)))

    def test_jpeg_orientation(self):
        out = BytesIO()
        exif = Image.Exif()
        exif[274] = 6
        Image.new("RGB",(32,46)).save(out,"JPEG",exif=exif)
        self.assertEqual(decode(out.getvalue()).size,(46,32))


def decode_pixel(data):
    with Image.open(BytesIO(data)) as image:
        return image.getpixel((0,0))
