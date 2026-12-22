"""Check the generated native image cache against the original artwork.

These checks do not build a plugin or regenerate assets. Native pointer
rotation and thumb movement deliberately have no raster-equality claim: the
MPC performs those transforms. The discrete arc/meter pixels remain exact.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SKINS = ROOT / 'plugins/VoxShift/skins'
BASELINE = Path(os.environ.get('VOXSHIFT_UI_CACHE_BASELINE',
                               '/private/tmp/voxshift-ui-cache-baseline'))
sys.path.insert(0, str(ROOT / 'mpc-skin/scripts'))
import concept_art as art

ORIGINAL_PNG_BYTES = 20_544_872
ORIGINAL_RGBA_BYTES = 52_678_084
SOURCE_SHA256 = '49d0458f735b0e8967858d4782c7eabb8adac9e02a8ca37d1fdfa420e4a8a1ab'
TEXTURE_KEYS = {'image', 'filmStrip', 'foregroundImage', 'backgroundImage',
                'thumbImage', 'revealedImage', 'onImage', 'offImage'}
PARAMETERS = {'pitch': 1, 'formant': 2, 'drive': 5, 'mix': 6,
              'meter-left': 8, 'meter-right': 9}
METER_CELL_CENTERS = (12, 28.5, 45, 61.5, 79, 97, 115, 133, 150, 166, 183, 200.5,
                      218, 235.5, 253, 271, 289, 306, 323, 340.5, 357.5, 375, 393)
METER_SOURCE_FACES = {'meter-left': (1510, 1532), 'meter-right': (1689, 1711)}
METER_SOURCE_EDGES = (4, 20, 37, 53, 70, 88, 106, 124, 142, 158, 174, 192,
                      209, 227, 244, 262, 280, 298, 314, 332, 349, 366, 384, 402)
NORMAL_CELL_COUNTS = (0, 1, 2, 3, 4, 4, 5, 6, 7, 8, 9, 10, 11,
                      11, 12, 13, 14, 15, 16, 17, 18, 18, 19, 20, 21)
# Independently measured original white strokes, excluding bright arc glints.
# Coordinates are acquisition pixels with exclusive right/bottom edges.
TICK_ROIS = {
    'pitch': [(118,503,128,512),(105,479,112,483),(91,451,103,457),(91,421,98,423),
              (90,387,102,391),(104,357,111,361),(118,326,128,335),(146,302,152,309),
              (174,279,181,290),(210,270,214,278),(245,262,248,275),(280,270,283,278),
              (311,279,319,291),(340,303,346,309),(362,326,373,335),(378,357,386,362),
              (387,386,399,392),(390,420,416,424),(385,451,398,457),(376,479,384,484),
              (361,503,372,512)],
    'formant': [(548,503,559,512),(536,479,543,484),(522,451,534,457),(506,420,530,424),
                (522,386,534,391),(535,357,543,362),(549,326,560,335),(577,302,583,309),
                (604,279,612,291),(640,270,644,279),(674,263,678,275),(709,271,712,279),
                (740,279,748,291),(768,302,775,310),(791,326,801,335),(807,357,815,362),
                (816,386,828,391),(819,421,827,423),(815,451,827,457),(806,479,813,483),
                (790,503,801,512)],
    'drive': [(917,490,927,498),(907,469,914,473),(895,443,906,448),(896,418,903,420),
              (896,388,907,393),(909,366,915,370),(919,341,929,350),(942,323,948,330),
              (964,303,972,315),(994,297,997,304),(1021,290,1025,301),(1049,298,1053,305),
              (1075,304,1082,315),(1098,324,1103,329),(1116,341,1126,350),(1130,366,1135,370),
              (1137,388,1148,394),(1141,418,1148,420),(1138,443,1150,448),(1131,469,1137,473),
              (1118,490,1128,498)],
    'mix': [(1213,492,1223,500),(1203,470,1209,474),(1190,443,1201,448),(1192,418,1198,420),
            (1191,388,1202,393),(1204,366,1210,369),(1215,341,1225,349),(1238,323,1243,329),
            (1261,303,1268,314),(1290,297,1293,304),(1318,290,1322,301),(1347,297,1350,304),
            (1372,303,1380,315),(1395,323,1401,329),(1414,341,1423,350),(1427,366,1433,370),
            (1434,388,1446,393),(1439,418,1446,420),(1436,443,1448,448),(1429,470,1435,474),
            (1416,492,1426,500)],
}


def read_image(path):
    with Image.open(path) as image:
        return image.convert('RGBA')


def image_rect(rect):
    x, y, width, height = rect
    return x, y, x + width, y + height


def intersection(a, b):
    left, top = max(a[0], b[0]), max(a[1], b[1])
    right, bottom = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return [left, top, right - left, bottom - top] if right > left and bottom > top else None


def texture_names(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in TEXTURE_KEYS and isinstance(child, str) and child not in ('', 'Invalid'):
                yield child
            else:
                yield from texture_names(child)
    elif isinstance(value, list):
        for child in value:
            yield from texture_names(child)


def native_scene(page):
    """Expand reusable native components so assertions include their placement."""
    definitions = {item['key']: item['value']
                   for item in page['componentDefinitions']['localComponentDefinitions']}

    def resolve(handle, mappings):
        for _ in range(16):
            if handle in mappings and handle != mappings[handle]:
                handle = mappings[handle]
            elif '/' in handle and handle.rsplit('/', 1)[1] in mappings:
                prefix, tail = handle.rsplit('/', 1)
                result = prefix + '/' + mappings[tail]
                if result == handle:
                    break
                handle = result
            else:
                break
        return handle

    def walk(definition, parent=(0, 0), mappings=None, gates=()):
        mappings = mappings or {}
        for entry in definition.get('componentsData', []):
            own = dict(mappings)
            for mapping in entry.get('handle remapping', {}).get('map', []):
                own[mapping['key']] = resolve(mapping['value'], mappings)
            bounds = entry['bounds']
            x, y, width, height = map(float, bounds['bounds'].split())
            absolute = [parent[0] + x, parent[1] + y, width, height]
            active = gates + tuple(resolve(handle, own)
                                   for handle in bounds.get('additionalInvalidatingHandles', []))
            component = entry['componentData']
            if component['type'] in definitions:
                yield from walk(definitions[component['type']], absolute[:2], own, active)
            else:
                yield {'name': component['name'], 'type': component['type'],
                       'data': component['data'], 'bounds': absolute, 'gates': active,
                       'handle': resolve(component['data'].get('handleName', ''), own)}

    return list(walk(page['tabs'][0]['componentDefinition']))


@unittest.skipUnless((SKINS / 'image-cache.json').exists(), 'Generate the image cache first')
class ImageCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout = json.loads((SKINS / 'concept-layout.json').read_text())
        cls.inventory = json.loads((SKINS / 'image-cache.json').read_text())
        cls.page = json.loads((SKINS / 'TUI.json').read_text())['pageData']
        cls.scene = native_scene(cls.page)
        cls.source = read_image(art.SOURCE)
        cls.panel = read_image(SKINS / 'concept-panel.png')
        cls.images = {path.relative_to(SKINS).as_posix(): read_image(path)
                      for path in SKINS.rglob('*.png')}

    @classmethod
    def tearDownClass(cls):
        cls.source.close()
        cls.panel.close()
        for image in cls.images.values():
            image.close()

    def assertPixelsEqual(self, actual, expected, message=''):
        self.assertEqual(actual.size, expected.size, message)
        np.testing.assert_array_equal(np.asarray(actual), np.asarray(expected), err_msg=message)

    def assertTransparentPixelsAreEmpty(self, image, message=''):
        pixels = np.asarray(image)
        self.assertTrue(np.all(pixels[pixels[:, :, 3] == 0] == 0), message)

    def layer_bounds(self, name):
        return (self.layout['knobs'][name] if name in self.layout['knobs']
                else self.layout['meter_footprints'][name])

    def reconstruct(self, name, index):
        box = self.layer_bounds(name)
        canvas = self.panel.crop(image_rect(box))
        for patch in self.layout['layers'][name]['patches']:
            if patch['first'] <= index <= patch['last']:
                x, y, _, _ = patch['bounds']
                canvas.alpha_composite(self.images[patch['image']], (x - box[0], y - box[1]))
        return canvas

    def meter_face_samples(self, name, image):
        """Read original physical face centers, without a frame-generator oracle."""
        face = METER_SOURCE_FACES[name]
        source_x = round(sum(face)/2)
        raw = np.asarray(self.source)

        def sample(pixels, x, y):
            return pixels[y-1:y+2, x-1:x+2, :3].astype(float).mean(axis=(0, 1))

        gray = sample(raw, source_x, 327)
        yellow = sample(raw, source_x, 396)
        cyan = sample(raw, source_x, 432)
        green_threshold = (gray[1] + min(yellow[1], cyan[1])) / 2
        contrast_threshold = min(yellow[0]-yellow[2], cyan[2]-cyan[0]) / 2
        bounds = self.layout['meter_footprints'][name]
        native_x = round(source_x*self.panel.width/self.source.width)-bounds[0]
        pixels = np.asarray(image)
        samples = [sample(pixels, native_x,
                          round((299+center)*self.panel.height/self.source.height)-bounds[1])
                   for center in METER_CELL_CENTERS]
        return samples, green_threshold, contrast_threshold

    def test_source_resolution_layout_and_inventory_are_preserved(self):
        self.assertEqual(hashlib.sha256(art.SOURCE.read_bytes()).hexdigest(), SOURCE_SHA256)
        self.assertEqual(self.source.size, (1774, 887))
        self.assertEqual(self.panel.size, tuple(self.layout['size']))
        self.assertEqual(self.layout['source_sha256'], SOURCE_SHA256)
        self.assertEqual(self.inventory['source_sha256'], SOURCE_SHA256)
        self.assertEqual(self.inventory['generator_sha256'],
                         hashlib.sha256(Path(art.__file__).read_bytes()).hexdigest())
        if (BASELINE / 'concept-layout.json').exists():
            original = json.loads((BASELINE / 'concept-layout.json').read_text())
            for key in ('size', 'frames', 'fader_frames', 'knobs', 'readouts', 'buttons', 'meters', 'fader'):
                expected = original[key]
                if key == 'knobs':
                    expected = {**expected, 'drive': list(art.bounds((885,279,1160,530))),
                                'mix': [852,198,200,177]}
                self.assertEqual(self.layout[key], expected, key)

        recorded = {entry['filename']: entry for entry in self.inventory['images']}
        self.assertEqual(len(recorded), len(self.inventory['images']))
        self.assertEqual(set(recorded), set(self.images))
        total_file = total_rgba = 0
        signatures = set()
        for filename, image in self.images.items():
            with self.subTest(image=filename):
                path = SKINS / filename
                with Image.open(path) as encoded:
                    self.assertEqual((encoded.format, encoded.mode), ('PNG', 'RGBA'))
                rgba_bytes = image.width * image.height * 4
                self.assertEqual(recorded[filename], {'filename': filename, 'width': image.width,
                    'height': image.height, 'rgba_bytes': rgba_bytes, 'file_bytes': path.stat().st_size})
                signature = (image.size, hashlib.sha256(image.tobytes()).digest())
                self.assertNotIn(signature, signatures, 'Duplicate decoded bitmap stored twice')
                signatures.add(signature)
                total_file += path.stat().st_size
                total_rgba += rgba_bytes
        self.assertEqual(self.inventory['totals'],
                         {'images': len(self.images), 'rgba_bytes': total_rgba, 'file_bytes': total_file})
        self.assertLessEqual(total_file, ORIGINAL_PNG_BYTES // 10)
        self.assertLessEqual(total_rgba, ORIGINAL_RGBA_BYTES // 10)
        self.assertTrue(self.inventory['budgets_met'])
        self.assertEqual(set(texture_names(self.page)), set(self.images), 'Unused or missing native texture')
        for name in ('pitch', 'formant', 'drive', 'mix', 'output-fader', 'meter-left', 'meter-right',
                     'meter-left-hold', 'meter-right-hold'):
            self.assertNotIn(name + '.png', self.images, 'Old full-control atlas remains in the cache')

    def test_native_controls_reuse_the_materials_and_keep_continuous_parameters(self):
        replacements = {entry['key'] for entry in self.page['replacementStrings']}
        self.assertTrue(replacements.isdisjoint({'Parameter 0', 'Parameter 1', 'Parameter 2',
                                                'Parameter 5', 'Parameter 6', 'Parameter 8', 'Parameter 9'}))
        for name, pointer in self.layout['pointers'].items():
            with self.subTest(knob=name):
                controls = [entry for entry in self.scene if entry['name'] == name + ' pointer']
                self.assertEqual(len(controls), 1)
                control = controls[0]
                self.assertEqual(control['type'], 'Knob')
                self.assertEqual(control['data']['knobType'], 'RotatingImage')
                self.assertEqual(control['data']['foregroundImage'], pointer['image'])
                self.assertEqual(control['data']['imageScale'], 1.0)
                self.assertEqual(control['handle'], f'Parameter {PARAMETERS[name]}')
                self.assertEqual(control['bounds'], pointer['bounds'])
                self.assertFalse(np.any(np.asarray(self.images[control['data']['backgroundImage']])[:, :, 3]))
                drag = [entry for entry in self.scene if entry['name'] == name + ' drag']
                self.assertEqual(len(drag), 1)
                self.assertEqual(drag[0]['bounds'], self.layout['knobs'][name])
                self.assertEqual(drag[0]['handle'], control['handle'])
                self.assertEqual(drag[0]['data']['knobType'], 'ValueSlider')
                self.assertEqual(int(drag[0]['data']['textStyle']['colour'], 16) >> 24, 0)
                self.assertGreater(self.scene.index(drag[0]), self.scene.index(control))
        thumbs = [entry for entry in self.scene if 'thumbImage' in entry['data']]
        self.assertEqual(len(thumbs), 1)
        self.assertEqual(thumbs[0]['type'], 'Slider')
        self.assertEqual(thumbs[0]['data']['sliderType'], 'TrackAndThumb')
        self.assertEqual(thumbs[0]['data']['direction'], 'Vertical')
        self.assertFalse(thumbs[0]['data']['thumbTrackVisible'])
        self.assertEqual(thumbs[0]['data']['thumbImage'], self.layout['fader_thumb']['image'])
        self.assertEqual(thumbs[0]['bounds'], self.layout['fader'])
        self.assertEqual(thumbs[0]['handle'], 'Parameter 0')
        self.assertFalse(any(entry['data'].get('knobType') == 'FilmStrip' or
                             entry['data'].get('imageType') == 'FilmStrip' for entry in self.scene))

    def test_native_patch_ranges_and_transparent_pixels_describe_every_state(self):
        self.assertEqual(set(self.layout['layers']), set(PARAMETERS))
        for name, layer in self.layout['layers'].items():
            count = 25 if name.startswith('meter-') else 65
            self.assertEqual(layer['frames'], count)
            prefix = name + (' segment ' if name.startswith('meter-') else ' arc ')
            entries = [entry for entry in self.scene if entry['name'].startswith(prefix)]
            self.assertEqual(len(entries), len(layer['patches']))
            for entry, patch in zip(entries, layer['patches']):
                with self.subTest(layer=name, bounds=patch['bounds']):
                    self.assertEqual(entry['type'], 'Image')
                    self.assertEqual(entry['data']['imageType'], 'Regular')
                    self.assertEqual(entry['data']['image'], patch['image'])
                    self.assertEqual(entry['bounds'], patch['bounds'])
                    self.assertEqual(entry['gates'], (f"RangedEnabling/{patch['first']}/{patch['last']}/{count}/Parameter {PARAMETERS[name]}",))
                    self.assertTrue(0 <= patch['first'] <= patch['last'] < count)
                    image = self.images[patch['image']]
                    self.assertEqual(image.size, tuple(patch['bounds'][2:]))
                    alpha = np.asarray(image)[:, :, 3]
                    self.assertTrue(np.all((alpha == 0) | (alpha == 255)))
                    self.assertTrue(np.any(alpha))
                    self.assertTransparentPixelsAreEmpty(image, patch['image'])
                    box = self.layer_bounds(name)
                    self.assertEqual(intersection(box, patch['bounds']), patch['bounds'])

    def test_firmware_layers_have_explicit_visibility_and_full_button_touch_coverage(self):
        # Inspect serialized firmware input directly. The desktop resolver's
        # wrapped-Data substitution and rectangular hit model are not evidence
        # of what the device accepts.
        def entries(value):
            if isinstance(value, dict):
                if 'componentData' in value and 'bounds' in value:
                    yield value
                for child in value.values():
                    yield from entries(child)
            elif isinstance(value, list):
                for child in value:
                    yield from entries(child)

        native_entries = list(entries(self.page))
        regular_images = 0
        buttons = 0
        conditional_handles = 0
        for entry in native_entries:
            component = entry['componentData']
            data = component['data']
            if component['type'] == 'Image' and data.get('imageType') == 'Regular' and 'handleName' not in data:
                regular_images += 1
                self.assertEqual(entry['bounds']['showWhenDataModelInvalid'], 'Show', component['name'])
            if component['type'] == 'Button':
                buttons += 1
                # Audit each built-in widget's serialized binding directly;
                # native_scene's alias resolver must not conceal a Data alias.
                name = component['name']
                parameter = (3 if name in ('link indicator','link hit target') else 7 if name in ('bypass indicator','bypass hit target') else
                             4 if name.split()[0] in ('transpose','quantize','robot') else
                             10 if name.split()[0] in ('previous','next') else None)
                self.assertIsNotNone(parameter, 'Unrecognized button route: '+name)
                self.assertEqual(data['handleName'], f'Parameter {parameter}', name)
                self.assertEqual(entry['handle remapping']['map'], [], name)
            for handle in entry['bounds'].get('additionalInvalidatingHandles', []):
                conditional_handles += 1
                if handle.startswith(('RangedEnabling/', 'IndexedEnabling/')):
                    self.assertNotIn('/Data', handle, 'Wrapped Data depends on unverified firmware remapping')

        self.assertGreater(regular_images, 0)
        self.assertEqual(buttons, 38)
        self.assertEqual(conditional_handles, 717)
        self.assertEqual(set(self.layout['touch_images']),
                         {'link','bypass','transpose','quantize','robot','previous','next'})
        self.assertEqual(len({self.layout['touch_images'][name]
                              for name in ('transpose','quantize','robot')}), 1)
        final_targets = 0
        for name, filename in self.layout['touch_images'].items():
            with self.subTest(touch_image=name):
                image = self.images[filename]
                width,height = self.layout['buttons'][name][2:]
                self.assertGreaterEqual(image.width, width)
                self.assertGreaterEqual(image.height, height)
                if name not in ('transpose','quantize','robot'):
                    self.assertEqual(image.size, (width,height))
                # A centered native image covers every target pixel, including
                # edges/captions. Nonzero alpha is intentional for device hit
                # testing; the old transparent hit.png remains available only
                # for passive uses and legacy underlays.
                left,top = (image.width-width)//2,(image.height-height)//2
                pixels = np.asarray(image)[top:top+height,left:left+width]
                self.assertEqual(pixels.shape, (height,width,4))
                self.assertTrue(np.all(pixels[:,:,3] == 3))
                self.assertTrue(np.all(pixels[:,:,:3] == 0))
                active = [entry for entry in native_entries
                          if (name in ('link','bypass') and entry['componentData']['name'].startswith(name+' from ')) or
                          entry['componentData']['name'] == name+' hit target' or
                          entry['componentData']['name'].startswith(name+' preset hit ')]
                self.assertEqual(len(active), 7 if name in ('previous','next') else 1)
                final_targets += len(active)
                if name in ('link','bypass'):
                    self.assertEqual({entry['componentData']['name'] for entry in active}, {name+' hit target'})
                for entry in active:
                    self.assertEqual(entry['componentData']['type'], 'Button')
                    data = entry['componentData']['data']
                    self.assertEqual((data['onImage'],data['offImage']), (filename,filename))
                    if name in ('link','bypass'):
                        self.assertEqual((data['buttonId'],data['numButtonsInGroup']), (1,1))
                        self.assertEqual(entry['bounds'].get('additionalInvalidatingHandles', []), [])
        self.assertEqual(final_targets, 19)

    def test_boolean_controls_use_native_state_and_final_unconditional_targets(self):
        # A native boolean Button owns both the state image and the toggle
        # action. No choice-index visibility gate may hide the input surface.
        definitions = {item['key']: item['value']
                       for item in self.page['componentDefinitions']['localComponentDefinitions']}
        entries = definitions['Concept surface']['componentsData']
        indexed = {entry['componentData']['name']: (index, entry)
                   for index, entry in enumerate(entries)}
        for name, parameter in (('link', 3), ('bypass', 7)):
            light_index, indicator = indexed[name+' indicator']
            target_index, target = indexed[name+' hit target']
            self.assertGreater(target_index, light_index)
            self.assertFalse(any(label.startswith(name+' from ') or label == name+' light' for label in indexed))
            light = self.layout['button_lights'][name]
            self.assertEqual(indicator['bounds']['bounds'], ' '.join(map(str, light['bounds'])))
            self.assertEqual(target['bounds']['bounds'], ' '.join(map(str, self.layout['buttons'][name])))
            for entry in (indicator, target):
                data = entry['componentData']['data']
                self.assertEqual(entry['componentData']['type'], 'Button')
                self.assertEqual(entry['bounds']['acceptsHWFocus'], 'No')
                self.assertEqual(entry['bounds'].get('additionalInvalidatingHandles', []), [])
                self.assertEqual(entry['handle remapping']['map'], [])
                self.assertEqual((data['handleName'], data['buttonId'], data['numButtonsInGroup']),
                                 (f'Parameter {parameter}', 1, 1))
            self.assertEqual((indicator['componentData']['data']['onImage'],
                              indicator['componentData']['data']['offImage']), (light['image'], 'hit.png'))
            touch = self.layout['touch_images'][name]
            self.assertEqual((target['componentData']['data']['onImage'],
                              target['componentData']['data']['offImage']), (touch, touch))
            # The indicator is completely covered by the final input surface;
            # later unrelated artwork must not cover any part of that surface.
            box = self.layout['buttons'][name]
            self.assertEqual(intersection(box, light['bounds']), light['bounds'])
            for entry in entries[target_index+1:]:
                bounds = list(map(int, entry['bounds']['bounds'].split()))
                self.assertIsNone(intersection(box, bounds), entry['componentData']['name'])

    def test_all_arc_and_meter_states_reconstruct_exact_visible_pixels(self):
        for name, layer in self.layout['layers'].items():
            if name in art.KNOBS:
                box, center, radius = art.KNOBS[name]
                body, pointer, frames = art.knob_parts(self.source, box, center, radius,
                                                      bipolar=name in ('pitch', 'formant'))
                body.close()
                pointer.close()
                bounds = self.layout['knobs'][name]
            else:
                frames = list(art.meter_frames(self.source, art.METERS[name]))
                bounds = self.layout['meter_footprints'][name]
            visible = np.ones((bounds[3], bounds[2]), dtype=bool)
            expected_occlusions = [rect for button in art.BUTTONS.values()
                                   if (rect := intersection(bounds, list(art.bounds(button))))]
            self.assertEqual(sorted(layer.get('occlusions', [])), sorted(expected_occlusions))
            for x, y, width, height in layer.get('occlusions', []):
                visible[y-bounds[1]:y-bounds[1]+height, x-bounds[0]:x-bounds[0]+width] = False
            try:
                for index, expected in enumerate(frames):
                    with self.subTest(layer=name, frame=index):
                        actual = self.reconstruct(name, index)
                        np.testing.assert_array_equal(np.asarray(actual)[visible], np.asarray(expected)[visible])
                        actual.close()
            finally:
                for frame in frames:
                    frame.close()

    def test_drive_ring_is_centered_neutral_at_zero_and_one_unclipped_arc_at_every_value(self):
        # These coordinates come from the original chrome/ring measurements,
        # independently of the layout and the artwork extraction helper.
        source_box = (885,279,1160,530)
        self.assertEqual(art.KNOBS['drive'], (source_box, (1024,424), 88))
        bounds = self.layout['knobs']['drive']
        self.assertEqual(bounds, list(art.bounds(source_box)))
        pointer = self.layout['pointers']['drive']['bounds']
        self.assertEqual((pointer[0]+pointer[2]/2, pointer[1]+pointer[3]/2), (739,300))
        yy, xx = np.mgrid[:bounds[3], :bounds[2]]
        source_x = source_box[0] + (xx+.5)*(source_box[2]-source_box[0])/bounds[2] - .5
        source_y = source_box[1] + (yy+.5)*(source_box[3]-source_box[1])/bounds[3] - .5
        radius = np.hypot(source_x-1024, source_y-424)
        travel = (np.degrees(np.arctan2(source_y-424, source_x-1024))-135) % 360
        annulus = (radius >= 90) & (radius <= 132)
        core = (radius >= 94) & (radius <= 116)
        zero = self.reconstruct('drive', 0)
        signatures = set()
        try:
            base = np.asarray(zero).astype(int)
            # Neutral tick protection has a few dark antialias tail pixels;
            # measured violet excess above 12 identifies residual ring color.
            purple = np.minimum(base[:,:,0]-base[:,:,1], base[:,:,2]-base[:,:,1]) > 12
            self.assertFalse(np.any(purple & annulus), 'Drive 0 retains a fixed purple ring')
            for index in range(65):
                actual = self.reconstruct('drive', index)
                try:
                    pixels = np.asarray(actual).astype(int)
                    signatures.add(hashlib.sha256(actual.tobytes()).digest())
                    delta = np.max(np.abs(pixels[:,:,:3]-base[:,:,:3]), axis=2)
                    with self.subTest(frame=index):
                        # A clear native pixel around the dynamic footprint
                        # proves that the widened artwork does not crop it.
                        self.assertFalse(np.any(delta[0]) or np.any(delta[-1]) or
                                         np.any(delta[:,0]) or np.any(delta[:,-1]))
                        if index == 0:
                            continue
                        self.assertTrue(np.any(delta[core] > 20))
                        end = 270*index/64
                        for start in range(0,360,3):
                            sector = core & (travel >= start) & (travel < start+3)
                            if not np.any(sector):
                                continue
                            intensity = int(delta[sector].max())
                            # Five degrees allow only endpoint resampling;
                            # the interior must be one uninterrupted arc.
                            if start >= 5 and start+3 <= end-5:
                                self.assertGreater(intensity, 20, f'Gap in active arc near {start} degrees')
                            elif start >= end+5 and start+3 <= 355:
                                self.assertLessEqual(intensity, 20, f'Extra arc near {start} degrees')
                finally:
                    actual.close()
            self.assertEqual(len(signatures), 65, 'Drive lost distinct animation states')
        finally:
            zero.close()

    def test_mix_ring_and_pointer_share_the_measured_center_through_the_complete_sweep(self):
        # Independent source-art measurements locate the chrome face/ring at
        # (1319,423). The old crop cut into the left
        # track and rotated around the authored marker's tilted position.
        source_box = (1181,279,1458,530)
        self.assertEqual(art.KNOBS['mix'], (source_box, (1319,423), 88))
        bounds = self.layout['knobs']['mix']
        self.assertEqual(bounds, [852,198,200,177])
        pointer = self.layout['pointers']['mix']
        px,py,pw,ph = pointer['bounds']
        self.assertEqual((px+pw/2,py+ph/2), (952,300))
        self.assertEqual((pw,ph), (112,112))
        marker = self.images[pointer['image']]
        self.assertEqual(marker.size, (pw,ph))

        def marker_angle(image):
            # The bright authored marker core identifies direction without
            # allowing its soft asymmetric bloom to move the angular oracle.
            alpha = np.asarray(image)[:,:,3].astype(float)
            my,mx = np.mgrid[:image.height,:image.width]
            weights = np.where(alpha >= 160, alpha, 0)
            self.assertGreater(float(weights.sum()), 0)
            dx = np.average(mx+.5-image.width/2, weights=weights)
            dy = np.average(my+.5-image.height/2, weights=weights)
            return float(np.degrees(np.arctan2(dy,dx)) % 360)

        upright_error = (marker_angle(marker)-270+180) % 360-180
        self.assertLessEqual(abs(upright_error), 1, 'Mix canonical marker is not upright')
        yy,xx = np.mgrid[:bounds[3],:bounds[2]]
        source_x = source_box[0] + (xx+.5)*(source_box[2]-source_box[0])/bounds[2] - .5
        source_y = source_box[1] + (yy+.5)*(source_box[3]-source_box[1])/bounds[3] - .5
        radius = np.hypot(source_x-1319,source_y-423)
        travel = (np.degrees(np.arctan2(source_y-423,source_x-1319))-135) % 360
        annulus = (radius >= 90) & (radius <= 132)
        core = (radius >= 94) & (radius <= 116)
        outside_track = (radius < 86) | (radius > 135)
        tick_band = radius >= 135
        zero = self.reconstruct('mix',0)
        signatures = set()
        try:
            base = np.asarray(zero).astype(int)
            purple = np.minimum(base[:,:,0]-base[:,:,1],base[:,:,2]-base[:,:,1]) > 12
            self.assertFalse(np.any(purple & annulus), 'Mix 0 retains a fixed purple ring')
            for index in range(65):
                actual = self.reconstruct('mix',index)
                rotated = marker.rotate(135-270*index/64, resample=Image.Resampling.BICUBIC)
                try:
                    pixels = np.asarray(actual).astype(int)
                    signatures.add(hashlib.sha256(actual.tobytes()).digest())
                    delta = np.max(np.abs(pixels[:,:,:3]-base[:,:,:3]),axis=2)
                    end = 270*index/64
                    with self.subTest(frame=index):
                        self.assertFalse(np.any(delta[0]) or np.any(delta[-1]) or
                                         np.any(delta[:,0]) or np.any(delta[:,-1]),
                                         'Mix arc is cropped at the artwork boundary')
                        self.assertLessEqual(int(delta[outside_track].max()),20,
                                             'Mix arc intrudes into the face or outside the measured track')
                        expected_angle = (135+end) % 360
                        endpoint_error = (marker_angle(rotated)-expected_angle+180) % 360-180
                        self.assertLessEqual(abs(endpoint_error),1,
                                             'Mix native pointer and ring endpoint have different directions')
                        if index == 0:
                            continue
                        self.assertTrue(np.any(delta[core] > 20))
                        for start in range(0,360,3):
                            sector = core & (travel >= start) & (travel < start+3)
                            if not np.any(sector):
                                continue
                            intensity = int(delta[sector].max())
                            # Five degrees contain endpoint fitting only; all
                            # interior sectors must form one uninterrupted arc.
                            if start >= 5 and start+3 <= end-5:
                                self.assertGreater(intensity,20,f'Gap in Mix arc near {start} degrees')
                            elif start >= end+5 and start+3 <= 355:
                                self.assertLessEqual(intensity,20,f'Extra Mix arc near {start} degrees')
                        if index == 64:
                            self.assertLessEqual(int(delta[tick_band].max()),20,
                                                 'Full Mix arc spills into the outer tick band')
                finally:
                    actual.close()
                    rotated.close()
            self.assertEqual(len(signatures),65,'Mix lost distinct animation states')
        finally:
            zero.close()

    def test_all_original_knob_ticks_remain_visible_without_freezing_broad_arc_regions(self):
        original = self.source.resize(self.panel.size, Image.Resampling.LANCZOS)
        reference = np.asarray(original)
        try:
            for name, regions in TICK_ROIS.items():
                self.assertEqual(len(regions), 21)
                box = self.layout['knobs'][name]
                allowed = np.zeros((box[3],box[2]), dtype=bool)
                probes = []
                for region in regions:
                    left = int(np.floor(region[0]*self.panel.width/self.source.width))-1
                    top = int(np.floor(region[1]*self.panel.height/self.source.height))-1
                    right = int(np.ceil(region[2]*self.panel.width/self.source.width))+1
                    bottom = int(np.ceil(region[3]*self.panel.height/self.source.height))+1
                    expected = reference[top:bottom,left:right]
                    rgb = expected[:,:,:3].astype(int)
                    brightness = rgb.min(axis=2)
                    core = (brightness >= max(100,float(brightness.max())*.75)) & (np.ptp(rgb,axis=2)<30)
                    # A probe can extend past its knob art rectangle. Use the
                    # complete later-painted Link button there, including the
                    # part beyond the layer's clipped occlusion metadata.
                    occlusions = [*self.layout['layers'][name].get('occlusions',[]),
                                  self.layout['buttons']['link']]
                    for ox,oy,ow,oh in occlusions:
                        ix0,iy0,ix1,iy1 = max(left,ox),max(top,oy),min(right,ox+ow),min(bottom,oy+oh)
                        if ix1>ix0 and iy1>iy0:
                            core[iy0-top:iy1-top,ix0-left:ix1-left] = False
                    self.assertTrue(np.any(core), f'{name} source tick {region} has no visible original core')
                    probes.append((left,top,right,bottom,core,expected[core].copy()))
                    # Two additional native pixels beyond the authored probe
                    # contain the source expansion and fitting filter only.
                    ax0,ay0 = max(0,left-box[0]-2),max(0,top-box[1]-2)
                    ax1,ay1 = min(box[2],right-box[0]+2),min(box[3],bottom-box[1]+2)
                    if ax1>ax0 and ay1>ay0:
                        allowed[ay0:ay1,ax0:ax1] = True
                mask, material = art.knob_tick_materials(self.source, art.KNOBS[name][0])
                try:
                    protected = np.asarray(mask) != 0
                    self.assertEqual(mask.size, tuple(box[2:]))
                    self.assertTrue(np.any(protected))
                    self.assertFalse(np.any(protected & ~allowed), name + ' tick mask freezes a broad arc region')
                    np.testing.assert_array_equal(np.asarray(material),
                        reference[box[1]:box[1]+box[3],box[0]:box[0]+box[2]])
                finally:
                    mask.close()
                    material.close()
                # Native rotation preserves radius. Prove the moving pointer
                # cannot reach any checked tick at any intermediate angle.
                pointer = self.layout['pointers'][name]
                px,py,pw,ph = pointer['bounds']
                alpha = np.asarray(self.images[pointer['image']])[:,:,3]
                iy,ix = np.where(alpha != 0)
                moving_radius = float(np.hypot(ix+.5-pw/2, iy+.5-ph/2).max())
                pivot_x,pivot_y = px+pw/2,py+ph/2
                for left,top,right,bottom,core,_ in probes:
                    ty,tx = np.where(core)
                    tick_radius = np.hypot(tx+left+.5-pivot_x, ty+top+.5-pivot_y)
                    self.assertLess(moving_radius+2, float(tick_radius.min()),
                                    name + ' rotating pointer can cover a scale tick')
                for index in range(65):
                    canvas = self.panel.copy()
                    try:
                        for patch in self.layout['layers'][name]['patches']:
                            if patch['first'] <= index <= patch['last']:
                                canvas.alpha_composite(self.images[patch['image']], tuple(patch['bounds'][:2]))
                        pixels = np.asarray(canvas)
                        for tick,(left,top,right,bottom,core,expected) in enumerate(probes):
                            with self.subTest(knob=name,frame=index,tick=tick):
                                np.testing.assert_array_equal(pixels[top:bottom,left:right][core], expected,
                                    err_msg='Original white tick is recolored or obscured')
                    finally:
                        canvas.close()
        finally:
            original.close()

    def test_meter_off_cells_use_original_gray_material_without_negative_imprints(self):
        # The original yellow and white cells caused the reported dark shapes.
        # Judge their OFF replacements against the untouched gray cell in the
        # source, independently of the animation factorer's output.
        for name, box in art.METERS.items():
            with self.subTest(meter=name):
                footprint = art.METER_FOOTPRINTS[name]
                original = self.source.crop(footprint)
                off, on = art.meter_materials(self.source, box)
                try:
                    raw, dark, lit = map(np.asarray, (original, off, on))
                    self.assertEqual(self.layout['meter_footprints'][name], list(art.bounds(footprint)))
                    np.testing.assert_array_equal(dark[20:37], raw[20:37],
                                                  err_msg=name + ' original gray cell')

                    gray = original.crop((0, 20, original.width, 37))
                    try:
                        for top, bottom in ((4, 20), (88, 106), (106, 124), (124, 142)):
                            expected = gray.resize((original.width, bottom-top), Image.Resampling.LANCZOS)
                            try:
                                self.assertPixelsEqual(off.crop((0, top, original.width, bottom)), expected,
                                                       f'{name} clean full-shell OFF material at {top}')
                            finally:
                                expected.close()
                    finally:
                        gray.close()

                    # Complete the four unlit upper cells with original
                    # yellow material, preserving the two painted yellow
                    # cells and all other existing lit cells and gaps.
                    unchanged = np.ones(raw.shape[:2], dtype=bool)
                    unchanged[4:70] = False
                    unchanged[106:124] = False
                    np.testing.assert_array_equal(lit[unchanged], raw[unchanged],
                                                  err_msg=name + ' original ON material')
                    yellow = original.crop((0, 88, original.width, 106))
                    try:
                        for top, bottom in ((4, 20), (20, 37), (37, 53), (53, 70)):
                            expected = yellow.resize((original.width, bottom-top), Image.Resampling.LANCZOS)
                            try:
                                self.assertPixelsEqual(on.crop((0, top, original.width, bottom)), expected,
                                                       f'{name} original yellow ON cell at {top}')
                            finally:
                                expected.close()
                    finally:
                        yellow.close()
                    np.testing.assert_array_equal(lit[106:124], raw[124:142],
                                                  err_msg=name + ' original adjacent cyan cell')
                    for top, bottom in ((0, 4), (402, 406)):
                        cap = dark[top:bottom, :, :3]
                        self.assertTrue(np.all(np.ptp(cap.astype(int), axis=2) == 0),
                                        name + ' OFF cap retains a colored glow')
                        expected_luma = np.rint(raw[top:bottom, :, :3] @ np.array((.2126, .7152, .0722)))
                        np.testing.assert_array_equal(cap[:, :, 0], expected_luma,
                                                      err_msg=name + ' original cap luminance geometry')
                    self.assertPixelsEqual(self.reconstruct(name, 0), art.fit(off, footprint), name + ' cached OFF')
                    normal_full = off.copy()
                    normal_full.paste(on.crop((0, 37, on.width, on.height)), (0, 37))
                    expected_full = art.fit(normal_full, footprint)
                    fitted_off = art.fit(off, footprint)
                    try:
                        # Native zero is fixed by the adjacent tick, so the
                        # final fitting cannot bleed light above that row.
                        zero_row = 237-self.layout['meter_footprints'][name][1]
                        expected_full.paste(fitted_off.crop((0, 0, fitted_off.width, zero_row)), (0, 0))
                        self.assertPixelsEqual(self.reconstruct(name, 24), expected_full,
                                               name + ' full normal level below the zero tick')
                    finally:
                        normal_full.close()
                        expected_full.close()
                        fitted_off.close()
                finally:
                    original.close()
                    off.close()
                    on.close()

    def test_all_normal_meter_states_light_whole_cells_below_the_zero_tick(self):
        # Expected physical counts at the 25 normalized positions. The three
        # repeated counts retain 25 UI states across 21 normal painted cells.
        for name in art.METERS:
            for state, count in enumerate(NORMAL_CELL_COUNTS):
                actual = self.reconstruct(name, state)
                try:
                    samples, green_threshold, contrast_threshold = self.meter_face_samples(name, actual)
                    illuminated = [row for row, rgb in enumerate(samples) if rgb[1] > green_threshold]
                    with self.subTest(meter=name, state=state):
                        self.assertEqual(illuminated, list(range(23-count, 23)))
                        for row in illuminated:
                            rgb = samples[row]
                            contrast = rgb[0]-rgb[2] if row < 6 else rgb[2]-rgb[0]
                            self.assertGreater(contrast, contrast_threshold,
                                               'Normal cell lacks original yellow/cyan color')
                finally:
                    actual.close()

    def test_meter_zero_matches_the_painted_ticks_and_all_normal_frames_stay_below_it(self):
        scale = self.layout['meter_scale']
        self.assertEqual((scale['zero_y'], scale['clip_cells'], scale['normal_cells']), (237, 2, 21))
        panel = np.asarray(self.panel)
        for left, right in ((1130, 1147), (1176, 1195)):
            profile = panel[230:242, left:right, :3].min(axis=2).max(axis=1)
            bright_rows = (np.flatnonzero(profile > 100)+230).tolist()
            self.assertEqual(bright_rows, [235, 236], 'The original horizontal tick moved')
            self.assertEqual(scale['zero_y'], bright_rows[-1]+1)
        self.assertEqual(sorted(label['text'] for label in scale['labels']), ['0', '0', 'dBFS', 'dBFS'])
        for name in art.METERS:
            bounds = self.layout['meter_footprints'][name]
            zero_row = scale['zero_y']-bounds[1]
            off = self.reconstruct(name, 0)
            try:
                expected = np.asarray(off)[:zero_row]
                for state in range(25):
                    actual = self.reconstruct(name, state)
                    try:
                        with self.subTest(meter=name, state=state):
                            np.testing.assert_array_equal(np.asarray(actual)[:zero_row], expected,
                                                          err_msg='Normal level lights the clip-only zone')
                    finally:
                        actual.close()
            finally:
                off.close()

    def test_meter_shells_and_static_panel_halos_are_neutral_while_unlit(self):
        # Fixed acquisition coordinates include the observed side halos and
        # the fitting guard. Shrinking the declared control must not hide a
        # static colored imprint from this check.
        footprints = {'meter-left': (1493, 299, 1549, 705),
                      'meter-right': (1671, 299, 1731, 705)}

        def color_scores(pixels):
            rgb = np.asarray(pixels).astype(int)[:, :, :3]
            red, green, blue = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
            return {'yellow': np.minimum(red-blue, green-blue),
                    'cyan': np.minimum(green-red, blue-red),
                    'red': np.minimum(red-green, red-blue)}

        for name, footprint in footprints.items():
            self.assertEqual(art.METER_FOOTPRINTS[name], footprint)
            bounds = self.layout['meter_footprints'][name]
            self.assertEqual(bounds, list(art.bounds(footprint)))
            # The untouched upper gray cell supplies an independent neutral
            # color envelope, including its full bezel and surrounding panel.
            gray = self.source.crop((footprint[0], 319, footprint[2], 336))
            try:
                limits = {color: int(score.max()) + 2 for color, score in color_scores(gray).items()}
            finally:
                gray.close()

            def assert_neutral(image, mask, message):
                for color, score in color_scores(image).items():
                    if np.any(mask):
                        self.assertLessEqual(int(score[mask].max()), limits[color],
                                             f'{message}: fixed {color} glow in an unlit shell')

            static = self.panel.crop(image_rect(bounds))
            try:
                outside_control = np.ones((bounds[3], bounds[2]), dtype=bool)
                x, y, width, height = self.layout['meters'][name]
                outside_control[y-bounds[1]:y-bounds[1]+height,
                                x-bounds[0]:x-bounds[0]+width] = False
                self.assertTrue(np.any(outside_control))
                assert_neutral(static, outside_control, name + ' baked panel outside logical meter')
            finally:
                static.close()

            for index in range(25):
                # Three native pixels exclude the LANCZOS transition into a
                # genuinely lit row; zero is checked over the entire shell.
                count = NORMAL_CELL_COUNTS[index]
                cutoff = METER_SOURCE_EDGES[23-count] if count else 406
                unlit_rows = bounds[3] if index == 0 else max(0, int(cutoff*bounds[3]/406)-3)
                mask = np.zeros((bounds[3], bounds[2]), dtype=bool)
                mask[:unlit_rows] = True
                actual = self.reconstruct(name, index)
                try:
                    with self.subTest(meter=name, level=index):
                        assert_neutral(actual, mask, name + f' level {index}/24')
                finally:
                    actual.close()

    def test_clip_lights_fill_both_reserved_top_cells_with_channel_specific_native_gates(self):
        self.assertEqual(set(self.layout['clips']), set(art.METERS))
        for name, clip in self.layout['clips'].items():
            with self.subTest(meter=name):
                image = self.images[clip['image']]
                self.assertEqual(image.size, tuple(clip['bounds'][2:]))
                self.assertTransparentPixelsAreEmpty(image, name + ' clip')
                self.assertTrue(np.any(np.asarray(image)[:, :, 3]))
                bounds = self.layout['meter_footprints'][name]
                self.assertEqual(intersection(bounds, clip['bounds']), clip['bounds'])
                self.assertLessEqual(clip['bounds'][1] + clip['bounds'][3],
                                     self.layout['meter_scale']['zero_y'])
                controls = [entry for entry in self.scene if entry['name'] == name + ' clip']
                self.assertEqual(len(controls), 1)
                control = controls[0]
                self.assertEqual(control['type'], 'Image')
                self.assertEqual(control['data']['imageType'], 'Regular')
                self.assertEqual(control['data']['image'], clip['image'])
                self.assertEqual(control['bounds'], clip['bounds'])
                self.assertEqual(control['gates'],
                                 (f'RangedEnabling/1000/1000/1001/Parameter {PARAMETERS[name]}',))
                gate = control['gates'][0].split('/')
                first, last, count = map(int, gate[1:4])
                self.assertLess(round(.999 * (count-1)), first, 'Nonclipping maximum exposes red')
                self.assertTrue(first <= round(1.0 * (count-1)) <= last)

                full = self.reconstruct(name, 24)
                clipped = full.copy()
                try:
                    clipped.alpha_composite(image, (clip['bounds'][0]-bounds[0], clip['bounds'][1]-bounds[1]))
                    footprint = art.METER_FOOTPRINTS[name]
                    logical = art.METERS[name]
                    left, right = (3, 33) if name == 'meter-left' else (10, 37)
                    source_x = logical[0]-footprint[0] + (left+right)//2
                    native_x = round(source_x * bounds[2] / (footprint[2]-footprint[0]))
                    normal, red = np.asarray(full), np.asarray(clipped)
                    for index, source_y in enumerate(METER_CELL_CENTERS):
                        native_y = round(source_y * bounds[3] / 406)
                        before = normal[native_y-1:native_y+2, native_x-1:native_x+2]
                        after = red[native_y-1:native_y+2, native_x-1:native_x+2]
                        if index < 2:
                            rgb = after[:, :, :3].astype(float).mean(axis=(0, 1))
                            self.assertGreater(rgb[0]-rgb[1], 80, 'Clip indication is not red')
                            self.assertGreater(rgb[0]-rgb[2], 80, 'Clip indication is not red')
                            self.assertFalse(np.array_equal(before, after))
                        else:
                            np.testing.assert_array_equal(after, before,
                                                          err_msg=f'{name} clip changes physical cell {index}')
                    zero_row = self.layout['meter_scale']['zero_y']-bounds[1]
                    np.testing.assert_array_equal(red[zero_row:], normal[zero_row:],
                                                  err_msg=name + ' clipping changes pixels below the zero tick')
                    self.assertTrue(np.any(red[zero_row-1] != normal[zero_row-1]),
                                    'Clip indication does not reach the lower edge of the zero tick')
                finally:
                    full.close()
                    clipped.close()

    def test_clip_and_peak_hold_final_composites_have_no_white_leakage(self):
        for name in art.METERS:
            bounds = self.layout['meter_footprints'][name]
            normal = self.reconstruct(name, 24)
            clip = self.layout['clips'][name]
            expected_clip = normal.copy()
            expected_clip.alpha_composite(self.images[clip['image']],
                                           (clip['bounds'][0]-bounds[0], clip['bounds'][1]-bounds[1]))
            overlays = [entry for entry in self.scene
                        if entry['name'].startswith(name + ' peak hold ') or entry['name'] == name + ' clip']
            try:
                for held_index in (23, 24):
                    for level in (.999, 1.0):
                        actual = normal.copy()
                        try:
                            for entry in overlays:
                                visible = True
                                for gate in entry['gates']:
                                    fields = gate.split('/')
                                    self.assertEqual(fields[0], 'RangedEnabling')
                                    first, last, count = map(int, fields[1:4])
                                    handle = '/'.join(fields[4:])
                                    if handle == f'Hold/Parameter {PARAMETERS[name]}':
                                        value = held_index / 24
                                    else:
                                        self.assertEqual(handle, f'Parameter {PARAMETERS[name]}')
                                        value = level
                                    visible = visible and first <= round(value*(count-1)) <= last
                                if visible:
                                    rect = entry['bounds']
                                    actual.alpha_composite(self.images[entry['data']['image']],
                                                           (int(rect[0]-bounds[0]), int(rect[1]-bounds[1])))
                            with self.subTest(meter=name, hold=held_index, level=level):
                                if level == 1.0:
                                    # Exact final pixels include the previously
                                    # exposed white speckles at native y212/213
                                    # and the corrected marker's current area.
                                    self.assertPixelsEqual(actual, expected_clip,
                                                           name + ' clip must fully suppress the white hold')
                                else:
                                    hold = self.layout['holds'][name]
                                    position = next(item for item in hold['positions']
                                                    if item['index'] == held_index)
                                    expected_hold = normal.copy()
                                    try:
                                        expected_hold.alpha_composite(self.images[hold['image']],
                                            (position['bounds'][0]-bounds[0], position['bounds'][1]-bounds[1]))
                                        self.assertPixelsEqual(actual, expected_hold,
                                                               name + ' nonclip peak hold must remain visible')
                                        self.assertFalse(np.array_equal(np.asarray(actual), np.asarray(normal)))
                                    finally:
                                        expected_hold.close()
                        finally:
                            actual.close()
            finally:
                normal.close()
                expected_clip.close()

    def test_pointer_fader_and_button_original_rgba_materials(self):
        for name, (box, center, radius) in art.KNOBS.items():
            body, pointer, frames = art.knob_parts(self.source, box, center, radius,
                                                  bipolar=name in ('pitch', 'formant'))
            try:
                material = self.layout['pointers'][name]
                self.assertPixelsEqual(self.images[material['image']], pointer, name)
                x, y, width, height = material['bounds']
                self.assertEqual(width, height)
                self.assertEqual(width % 2, 0)
                self.assertEqual(pointer.size, (width, height))
                self.assertTransparentPixelsAreEmpty(pointer, name)
                original = self.layout['knobs'][name]
                expected_center = (original[0] + round((center[0]-box[0]) * original[2] / (box[2]-box[0])),
                                   original[1] + round((center[1]-box[1]) * original[3] / (box[3]-box[1])))
                self.assertEqual((x + width // 2, y + height // 2), expected_center)
            finally:
                body.close()
                pointer.close()
                for frame in frames:
                    frame.close()
        rail, cap = art.fader_parts(self.source)
        try:
            material = self.layout['fader_thumb']
            self.assertEqual(material['bounds'], self.layout['fader'])
            self.assertEqual(tuple(material['size']), cap.size)
            self.assertPixelsEqual(self.images[material['image']], cap, 'Original fader cap')
            self.assertPixelsEqual(self.panel.crop(image_rect(self.layout['fader'])), rail, 'Static fader rail')
        finally:
            rail.close()
            cap.close()
        for name, box in art.BUTTONS.items():
            off, on = art.button_images(self.source, name, box)
            try:
                bounds = self.layout['buttons'][name]
                actual = self.panel.crop(image_rect(bounds))
                self.assertPixelsEqual(actual, off, name + ' off')
                patch = self.layout['button_lights'][name]
                image = self.images[patch['image']]
                control_name = name+' indicator' if name in ('link','bypass') else name+' light'
                controls = [entry for entry in self.scene if entry['name'] == control_name]
                self.assertEqual(len(controls), 1)
                self.assertEqual(controls[0]['bounds'], patch['bounds'])
                if name in ('link','bypass'):
                    # The bool widget now selects these same original pixels
                    # itself; its OFF image must leave the static face intact.
                    self.assertEqual(controls[0]['type'], 'Button')
                    data = controls[0]['data']
                    self.assertEqual((data['onImage'], data['offImage']), (patch['image'], 'hit.png'))
                    self.assertEqual((data['handleName'], data['buttonId'], data['numButtonsInGroup']),
                                     (f'Parameter {3 if name == "link" else 7}', 1, 1))
                    self.assertEqual(controls[0]['gates'], ())
                    self.assertFalse(np.asarray(self.images[data['offImage']]).any())
                else:
                    self.assertEqual(controls[0]['type'], 'Image')
                    self.assertEqual(controls[0]['data']['image'], patch['image'])
                    parameter = 7 if name == 'bypass' else 4
                    count = 2 if parameter != 4 else 3
                    index = 1 if parameter != 4 else ('transpose', 'quantize', 'robot').index(name)
                    self.assertEqual(controls[0]['gates'],
                                     (f'IndexedEnabling/{index}/{count}/Parameter {parameter}',))
                self.assertTransparentPixelsAreEmpty(image, name + ' light')
                actual.alpha_composite(image, (patch['bounds'][0]-bounds[0], patch['bounds'][1]-bounds[1]))
                self.assertPixelsEqual(actual, on, name + ' on')
                actual.close()
            finally:
                off.close()
                on.close()
        for name, box in (('previous', (524, 781, 591, 859)), ('next', (1097, 781, 1170, 859))):
            expected = art.fit(self.source.crop(box), box)
            actual = self.panel.crop(image_rect(self.layout['buttons'][name]))
            try:
                self.assertPixelsEqual(actual, expected, name + ' original fitted arrow')
            finally:
                expected.close()
                actual.close()

    def test_hold_marker_is_one_reused_rgba_bitmap_for_all_24_positions(self):
        # Acquisition coordinates of the painted cell faces and gutter bands,
        # independent of the hold-placement helper used by the generator.
        source_faces = METER_SOURCE_FACES
        cell_edges = METER_SOURCE_EDGES
        for name, hold in self.layout['holds'].items():
            self.assertEqual([position['index'] for position in hold['positions']], list(range(1, 25)))
            entries = [entry for entry in self.scene if entry['name'].startswith(name + ' peak hold ')]
            self.assertEqual(len(entries), 24)
            self.assertEqual({entry['data']['image'] for entry in entries}, {hold['image']})
            marker = self.images[hold['image']]
            face_left, face_right = source_faces[name]
            native_left = round(face_left * self.panel.width / self.source.width)
            native_right = round(face_right * self.panel.width / self.source.width)
            self.assertEqual(marker.size, (native_right-native_left, 3))
            self.assertTrue(np.all(np.asarray(marker) == [220, 255, 250, 230]))
            observed_rows = []
            for entry, position in zip(entries, hold['positions']):
                self.assertEqual(entry['bounds'], position['bounds'])
                self.assertEqual(set(entry['gates']),
                                 {f"RangedEnabling/{position['index']}/{position['index']}/25/Hold/Parameter {PARAMETERS[name]}",
                                  f'RangedEnabling/0/999/1001/Parameter {PARAMETERS[name]}'})
                self.assertEqual(len(entry['gates']), 2)
                x, y, width, height = position['bounds']
                self.assertEqual((x, width, height), (native_left, native_right-native_left, 3))
                containing = []
                for row, (top, bottom) in enumerate(zip(cell_edges, cell_edges[1:])):
                    native_top = round((299+top) * self.panel.height / self.source.height)
                    native_bottom = round((299+bottom) * self.panel.height / self.source.height)
                    if native_top <= y and y+height <= native_bottom:
                        containing.append(row)
                self.assertEqual(len(containing), 1, 'Peak marker crosses a cell or touches a cap')
                row = containing[0]
                observed_rows.append(row)
                center = 299 + (cell_edges[row]+cell_edges[row+1])/2
                expected_y = round(center * self.panel.height / self.source.height - height/2)
                self.assertEqual(y, expected_y, 'Peak marker is not centered in the original painted cell')
                self.assertGreaterEqual(y, self.layout['meter_scale']['zero_y'])
                level = self.reconstruct(name, position['index'])
                try:
                    samples, threshold, _ = self.meter_face_samples(name, level)
                    illuminated = [index for index, rgb in enumerate(samples) if rgb[1] > threshold]
                    self.assertTrue(illuminated)
                    self.assertEqual(row, min(illuminated), 'Peak marker does not match the highest normal lit cell')
                finally:
                    level.close()
            self.assertEqual(set(observed_rows), set(range(2, 23)))
            self.assertTrue(all(a-b in (0, 1) for a, b in zip(observed_rows, observed_rows[1:])))
            self.assertEqual(observed_rows[11:13], [12, 12])
            self.assertEqual(len(set(tuple(position['bounds']) for position in hold['positions'])), 21)

    def test_button_targets_keep_their_declared_routes(self):
        definitions = {item['key']: item['value']
                       for item in self.page['componentDefinitions']['localComponentDefinitions']}
        entries = definitions['Concept surface']['componentsData']
        targets = [entry for entry in entries if ' hit ' in entry['componentData']['name'] or
                   entry['componentData']['name'].startswith(('link from ','bypass from '))]
        self.assertEqual(len(targets), 19)
        for name, parameter, count in (('link', 3, 2), ('bypass', 7, 2),
                                       ('transpose', 4, 3), ('quantize', 4, 3), ('robot', 4, 3),
                                       ('previous', 10, 7), ('next', 10, 7)):
            bounds = self.layout['buttons'][name]
            selected_states = range(count) if parameter in (3,7,10) else [0]
            for selected in selected_states:
                gate = f'IndexedEnabling/{selected}/{count}/Parameter {parameter}' if parameter == 10 else None
                for x, y in ((bounds[0]+1, bounds[1]+1),
                             (bounds[0]+bounds[2]-1, bounds[1]+bounds[3]-1),
                             (bounds[0]+bounds[2]/2, bounds[1]+bounds[3]/2)):
                    topmost = None
                    for entry in reversed(entries):
                        gates = entry['bounds'].get('additionalInvalidatingHandles', [])
                        if gates and gates != [gate]:
                            continue
                        left, top, width, height = map(float, entry['bounds']['bounds'].split())
                        if left <= x < left+width and top <= y < top+height:
                            topmost = entry
                            break
                    with self.subTest(button=name, selected=selected, point=(x, y)):
                        self.assertIsNotNone(topmost)
                        self.assertIn(topmost, targets)
                        self.assertEqual(topmost['componentData']['type'], 'Button')
                        self.assertEqual(topmost['bounds']['acceptsHWFocus'], 'No')
                        self.assertEqual(topmost['handle remapping']['map'], [])
                        data = topmost['componentData']['data']
                        self.assertEqual(data['handleName'], f'Parameter {parameter}')
                        expected = ((selected + (-1 if name == 'previous' else 1)) % 7 if parameter == 10
                                    else 1 if parameter in (3,7) else ('transpose', 'quantize', 'robot').index(name))
                        self.assertEqual((data['buttonId'], data['numButtonsInGroup']), (expected, 1 if parameter in (3,7) else count))
                        self.assertEqual(topmost['bounds'].get('additionalInvalidatingHandles',[]), [gate] if gate else [])
                        filename = self.layout['touch_images'][name]
                        self.assertEqual((data['onImage'],data['offImage']), (filename,filename))
                        self.assertTrue(np.all(np.asarray(self.images[filename])[:,:,3] == 3))

    @unittest.skipUnless((BASELINE / 'pitch.png').exists(), 'Original raster snapshot is unavailable')
    def test_unchanged_knob_and_fader_frames_match_the_frozen_original_assets(self):
        sequences = []
        for name, (box, center, radius) in art.KNOBS.items():
            if name in ('drive','mix'):
                # Both frozen small-knob sequences contain the geometry defects
                # covered by the independent 65-state regressions above.
                continue
            sequences.append((name, 65, art.knob_frames(self.source, box, center, radius,
                                                       bipolar=name in ('pitch', 'formant'))))
        # The 130 Pitch/Formant frames remain exact outside independently bounded
        # tick guards. All 49 original fader frames remain completely exact.
        sequences.append(('output-fader', 49, art.fader_frames(self.source)))
        for name, count, frames in sequences:
            frozen = read_image(BASELINE / (name + '.png'))
            mask = material = None
            if name in art.KNOBS:
                mask, material = art.knob_tick_materials(self.source, art.KNOBS[name][0])
                untouched = np.asarray(mask) == 0
            try:
                width, height = frozen.width, frozen.height // count
                observed = 0
                for index, frame in enumerate(frames):
                    with self.subTest(reference=name, frame=index):
                        expected = frozen.crop((0,index*height,width,(index+1)*height))
                        try:
                            if mask is None:
                                self.assertPixelsEqual(frame, expected)
                            else:
                                np.testing.assert_array_equal(np.asarray(frame)[untouched], np.asarray(expected)[untouched])
                        finally:
                            expected.close()
                    observed += 1
                    frame.close()
                self.assertEqual(observed, count)
            finally:
                frozen.close()
                if mask is not None:
                    mask.close()
                    material.close()


if __name__ == '__main__':
    unittest.main()
