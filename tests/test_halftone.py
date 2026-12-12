import unittest

from PIL import Image

from webb.canvas import Canvas
from webb.styles.halftone import RULE, swiss_type
from webb.subjects import SUBJECTS


class HalftoneTypeTest(unittest.TestCase):
    def test_caption_at_preview_and_full_sizes(self):
        # Exercise the actual font measurement and drawing without downloading a galaxy.
        for width in (320, 800, 960, 1280, 3840):
            with self.subTest(width=width):
                cv = Canvas(width, width * 9 // 16)
                poster = Image.new("RGB", (cv.w, cv.h))
                swiss_type(poster, cv, SUBJECTS["m82"], "#ffffff", (160, 160, 160))
                top = cv.h - cv.px(RULE)
                for start, end in ((15, 40), (40, 90)):
                    band = poster.crop((0, top + cv.px(start), cv.w, top + cv.px(end)))
                    self.assertIsNotNone(band.getbbox())
