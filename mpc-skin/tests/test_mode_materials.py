"""Check selected-mode fill and source captions independently of TUI input."""
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'mpc-skin/scripts'))
import concept_art as art


class ModeMaterialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Image.open(art.SOURCE) as image:
            cls.source = image.convert('RGBA')

    @classmethod
    def tearDownClass(cls):
        cls.source.close()

    def test_selected_modes_share_the_actual_transpose_body_bevel_and_glow(self):
        box = art.BUTTONS['transpose']
        with self.source.crop(box).convert('RGBA') as raw:
            original = art.fit(raw, box)
        try:
            expected = np.asarray(original)
            body = np.ones(expected.shape[:2], dtype=bool)
            # Independently bounded central text area. The complete rim/halo
            # and all face material outside it must be original Transpose
            # pixels, rather than a similar purple fill over different chrome.
            body[20:56,42:214] = False
            self.assertGreater(int(body.sum()), 12_000)
            for name in ('quantize', 'robot'):
                off, on = art.button_images(self.source, name, art.BUTTONS[name])
                try:
                    self.assertEqual(on.size, art.bounds(art.BUTTONS[name])[2:])
                    left = (on.width-original.width)//2
                    actual = np.asarray(on)[:,left:left+original.width]
                    np.testing.assert_array_equal(actual[body], expected[body],
                        err_msg=name+' selected body, bevel and glow must match Transpose')
                finally:
                    off.close()
                    on.close()
        finally:
            original.close()

    def test_inactive_faces_and_selected_transpose_keep_original_pixels(self):
        for name in ('transpose', 'quantize', 'robot'):
            box = art.BUTTONS[name]
            with self.source.crop(box).convert('RGBA') as raw:
                off_source = art.desaturate_glow(raw) if name == 'transpose' else raw.copy()
                expected = art.fit(off_source, box)
                off_source.close()
                off, on = art.button_images(self.source, name, box)
                try:
                    np.testing.assert_array_equal(np.asarray(off), np.asarray(expected), err_msg=name+' inactive art')
                    if name == 'transpose':
                        original_on = art.fit(raw, box)
                        try:
                            np.testing.assert_array_equal(np.asarray(on), np.asarray(original_on), err_msg='Original selected Transpose')
                        finally:
                            original_on.close()
                finally:
                    expected.close()
                    off.close()
                    on.close()

    def test_destination_caption_cores_remain_source_pixels(self):
        for name in ('quantize', 'robot'):
            with self.source.crop(art.BUTTONS[name]).convert('RGBA') as raw:
                selected = art._selected_mode_image(self.source, name, raw)
                fitted = art.fit(raw, art.BUTTONS[name])
                try:
                    before = np.asarray(fitted)
                    rgb = before[:, :, :3].astype('int16')
                    core = (rgb.min(2)>170)&(rgb.max(2)-rgb.min(2)<25)
                    area = np.zeros(core.shape, dtype=bool)
                    area[24:53,45:fitted.width-40] = True
                    core &= area
                    self.assertGreater(int(core.sum()), 100, name+' original fitted caption core')
                    np.testing.assert_array_equal(np.asarray(selected)[core], before[core], err_msg=name+' caption pixels')
                finally:
                    selected.close()
                    fitted.close()

    def test_source_caption_is_not_copied_into_destination_face(self):
        for name in ('quantize', 'robot'):
            with self.source.crop(art.BUTTONS[name]).convert('RGBA') as raw:
                selected = art._selected_mode_image(self.source, name, raw)
                fitted = art.fit(raw, art.BUTTONS[name])
                try:
                    before = np.asarray(fitted).astype('int16')[:,:,:3]
                    after = np.asarray(selected).astype('int16')[:,:,:3]
                    letters = (before.min(2)>85)&(before.max(2)-before.min(2)<40)
                    area = np.zeros(letters.shape, dtype=bool)
                    area[24:53,45:fitted.width-40] = True
                    with Image.fromarray(np.uint8((letters&area)*255)) as mask:
                        with mask.filter(ImageFilter.MaxFilter(3)) as expanded:
                            expected_letters = np.asarray(expanded)>0
                    selected_ink = (after.min(2)>110)&(after.max(2)-after.min(2)<35)&area
                    self.assertEqual(int(np.count_nonzero(selected_ink&~expected_letters)),0,
                        name+' must not contain strokes from the TRANSPOSE caption')
                finally:
                    selected.close()
                    fitted.close()

    def test_caption_repair_does_not_leave_a_rectangular_face_seam(self):
        for name in ('quantize', 'robot'):
            off, on = art.button_images(self.source, name, art.BUTTONS[name])
            try:
                left = (on.width-252)//2
                pixels = np.asarray(on).astype('int16')[:,left:left+252,:3]
                # Empty face left of either destination caption. A repaired
                # rectangle with different vertical illumination leaves a
                # sharp rise here even when body/rim pixels outside it match.
                face = pixels[27:48,45:55]
                self.assertLessEqual(int(np.abs(np.diff(face,n=2,axis=1)).max()),4,
                    name+' caption repair edge')
                self.assertLessEqual(int(np.abs(np.diff(face,n=2,axis=0)).max()),4,
                    name+' caption repair row illumination')
            finally:
                off.close()
                on.close()


if __name__ == '__main__':
    unittest.main()
