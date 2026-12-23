import itertools
import unittest
from unittest.mock import Mock
import numpy as np
from PIL import Image
from scripts.run_web import focus_point, render_edit, settings
from src.photoelevate.detection import Subject
from src.photoelevate.pipeline import iou
from src.photoelevate.suggestions import suggest, anchor, overlap


class Suggestions(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGB",(1024,1536))
        self.subject = Subject((390,575,450,750),.97,1)
        self.other = Subject((750,570,850,795),.99,1)
        self.server = Mock()
        self.cropper = self.server.models.cropper
        self.cropper.detect.return_value = [self.other,self.subject]
        self.cropper.variant = "geometry"
        self.cropper.scorer.score.side_effect = lambda im,boxes: ({"geometry":np.ones(len(boxes))},{})

    def test_lock(self):
        for item in (self.subject,self.other):
            point = item.box[:2]
            boxes,note = suggest(self.cropper,self.image,"3:4",True,point)
            self.assertEqual(len(boxes),3)
            for box in boxes:
                self.assertEqual(overlap(box,item.box),1)
                x,y,r,b = box
                self.assertEqual((r-x)*4,(b-y)*3)
            for a,b in itertools.combinations(boxes,2):
                self.assertLess(iou(a,b),.9)

    def test_fallback(self):
        self.cropper.detect.return_value = []
        boxes,note = suggest(self.cropper,self.image,"auto",True,(0,0))
        self.assertEqual(note,"Focus point")
        self.assertEqual(len(boxes),3)
        self.assertTrue(all(b[:2]==(0,0) for b in boxes))
        for bad in ["-1,2","1024,0","1,2,3"]:
            with self.assertRaises(ValueError):
                focus_point(bad,self.image.size)
        small = Subject((400,600,440,720),.6,1)
        self.assertIs(anchor(self.image.size,[self.subject,small],(415,620))[0],small)

    def test_choose_and_cache(self):
        options = settings("crop=auto&light=0&strength=80&style=recompose")
        headers = {"X-Point":"420,620"}
        for index in range(3):
            headers["X-Choice"] = str(index)
            result,boxes = render_edit(self.server,self.image,b"photo",options,headers)
            self.assertEqual(result.box,boxes[index])
        self.assertEqual(self.cropper.detect.call_count,1)
        headers["X-Choice"] = "-1"
        with self.assertRaises(ValueError):
            render_edit(self.server,self.image,b"photo",options,headers)
        headers.update({"X-Point":"760,650","X-Choice":"0"})
        render_edit(self.server,self.image,b"photo",options,headers)
        self.assertEqual(self.cropper.detect.call_count,2)
