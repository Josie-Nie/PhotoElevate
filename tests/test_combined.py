from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import Mock
import numpy as np
from PIL import Image
from src.photoelevate.pipeline import PhotoElevate, iou

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from preference_study import schedule, save, OPTIONS
from summarize_preferences import aggregate, audit, breakdown


class CombinedTests(unittest.TestCase):
    def test_order(self):
        editor=PhotoElevate.__new__(PhotoElevate)
        editor.cropper=Mock()
        editor.enhancer=Mock()
        def crop(im,ratio):
            box=(2,1,22,24)
            return Mock(box=box,image=im.crop(box))
        editor.cropper.recommend.side_effect=crop
        editor.enhancer.enhance.side_effect=lambda im,s:Image.new("RGB",im.size,(im.width,0,0))
        photo=Image.new("RGB",(30,40))
        self.assertEqual(editor.process(photo).image.getpixel((0,0))[0],20)
        self.assertEqual(editor.process(photo,order="enhance_first").image.getpixel((0,0))[0],30)
        np.testing.assert_array_equal(editor.process(photo,False,False).image,photo)
        self.assertEqual(iou((0,0,10,10),(0,0,5,10)),.5)

    def test_positions_and_anonymous_storage(self):
        ids=list(range(12))
        trials=schedule(ids,random.Random(7))
        for method in OPTIONS:
            for slot in range(4):
                self.assertEqual(sum(t["order"][slot]==method for t in trials),3)
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            with self.assertRaises(ValueError):
                save(trials,"test",folder)
            for i,row in enumerate(trials):
                row["choice"]=None if i==1 else row["order"][0]
            save(trials,"test",folder)
            counts,n,e=aggregate(folder,ids,"test")
            self.assertEqual((counts[None],n,e,sum(counts.values())),(1,1,0,12))
            self.assertEqual(aggregate(folder,ids,"other")[2],1)
            sessions, _ = audit(folder, ids, "test")
            breakdown(sessions, ids, folder)
            with Image.open(folder/'by_photo.png') as chart:
                self.assertEqual(chart.size, (980, 810))
            self.assertEqual(len((folder/"by_photo.csv").read_text().splitlines()), 13)
            save(trials, "test", folder)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                audit(folder, ids, "test")
