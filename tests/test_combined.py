import unittest
from unittest.mock import Mock
import numpy as np
from PIL import Image
from src.photoelevate.pipeline import PhotoElevate, iou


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
