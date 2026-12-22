"""Check selected-mode fill and source captions independently of TUI input."""
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image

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

    def test_all_selected_modes_have_the_same_purple_face_fill(self):
        strengths = []
        for name in ('transpose', 'quantize', 'robot'):
            off, on = art.button_images(self.source, name, art.BUTTONS[name])
            try:
                # Face interior above the caption, clear of the rim/halo.
                face = np.asarray(on).astype('int16')[15:27, 42:on.width-42, :3]
                purple = np.minimum(face[:, :, 0]-face[:, :, 1], face[:, :, 2]-face[:, :, 1])
                strengths.append(float(np.median(purple)))
                self.assertGreater(strengths[-1], 25, name+' needs a filled selected face, not just an outline')
            finally:
                off.close()
                on.close()
        self.assertLess(max(strengths)-min(strengths), 4, 'Selected face saturation should match Transpose')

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
                try:
                    before = np.asarray(raw)
                    rgb = before[:, :, :3].astype('int16')
                    core = (rgb.min(2)>170)&(rgb.max(2)-rgb.min(2)<25)
                    area = np.zeros(core.shape, dtype=bool)
                    area[38:73, 45:raw.width-43] = True
                    core &= area
                    self.assertGreater(int(core.sum()), 500, name+' original caption core')
                    np.testing.assert_array_equal(np.asarray(selected)[core], before[core], err_msg=name+' caption pixels')
                finally:
                    selected.close()

    def test_source_caption_is_not_copied_into_destination_face(self):
        for name in ('quantize', 'robot'):
            with self.source.crop(art.BUTTONS[name]).convert('RGBA') as raw:
                selected = art._selected_mode_image(self.source, name, raw)
                try:
                    gain = np.asarray(selected).astype('int16')[:, :, :3]-np.asarray(raw).astype('int16')[:, :, :3]
                    # This empty region would contain the original T/R strokes
                    # if the source caption leaked into the illumination field.
                    empty_face = gain[40:72, 52:82]
                    self.assertLessEqual(int(np.abs(np.diff(empty_face, n=2, axis=0)).max()), 4, name+' source-caption ghost')
                    self.assertLessEqual(int(np.abs(np.diff(empty_face, n=2, axis=1)).max()), 4, name+' source-caption ghost')
                finally:
                    selected.close()


if __name__ == '__main__':
    unittest.main()
