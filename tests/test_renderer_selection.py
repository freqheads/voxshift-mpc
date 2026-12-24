"""Build-selection/research-template contracts; discovery renders no audio."""
import hashlib
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import unittest

from dsp_lab.cpp import include_flags

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
import realtime_native


class SelectedRendererTemplate(unittest.TestCase):
    def test_selected_wrapper_preserves_frozen_research_template(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        historical = realtime_native.research_wrapper_source(current)
        # Original canonical wrapper used by the published077 native cohort.
        # An intentional wrapper revision requires an explicit new freeze.
        self.assertEqual(hashlib.sha256(historical.encode()).hexdigest(),
                         '7222ff903a1333705e1768b510ccaa81c4fb032136b2ad279b282d20c1d09d05')
        self.assertEqual(realtime_native.research_wrapper_source(historical), historical)

    def test_unknown_selector_revision_is_rejected(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        for before, after in (
                ('voxshift_detail::prepareSelectedEngine(engine_,float(sr));',
                 'voxshift_detail::anotherPreparation(engine_,float(sr));'),
                ('voxshift_detail::declaredTailSamples', 'anotherTail'),
                ('voxshift_detail::SelectedEngine engine_;', 'AnotherEngine engine_;')):
            with self.subTest(anchor=before), self.assertRaises(ValueError):
                realtime_native.research_wrapper_source(current.replace(before, after))


@unittest.skipUnless(shutil.which(os.environ.get('CXX', 'c++')), 'C++17 compiler unavailable')
class CompiledRendererSelection(unittest.TestCase):
    def test_engine_types_and_invalid_combinations(self):
        compiler = shlex.split(os.environ.get('CXX', 'c++'))
        flags = ['-std=c++17', '-fsyntax-only',
                 '-I' + str(ROOT / 'plugins/VoxShift/src'), *include_flags(), '-x', 'c++', '-']
        for definitions, selected, name, latency in (
                ([], 'vox::Engine', 'studio', 2048),
                (['VOXSHIFT_STUDIO_RENDERER=1'], 'vox::Engine', 'studio', 2048),
                (['VOXSHIFT_STUDIO_RENDERER=0'], 'vox::RealtimeEngine', 'rolling', 0),
                (['VOXSHIFT_STUDIO_RENDERER=0', 'VOXSHIFT_GUIDED_STEREO_RENDERER=1'],
                 'vox::GuidedStereoRealtimeEngine', 'rolling-independent', 0)):
            source = ('#include "VoxShiftRenderer.h"\n#include <type_traits>\n'
                      f'static_assert(std::is_same<voxshift_detail::SelectedEngine,{selected}>::value);\n'
                      f'static_assert(voxshift_detail::initialLatencySamples=={latency});\n'
                      f'static_assert(std::string_view(voxshift_detail::rendererName)=="{name}");\n')
            source = '#include <string_view>\n' + source
            with self.subTest(definitions=definitions):
                result = subprocess.run([*compiler, *['-D' + d for d in definitions], *flags],
                                        input=source, capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for definitions, expected in (
                (['VOXSHIFT_STUDIO_RENDERER=2'], 'VOXSHIFT_STUDIO_RENDERER must be 0 or 1'),
                (['VOXSHIFT_GUIDED_STEREO_RENDERER=2'], 'VOXSHIFT_GUIDED_STEREO_RENDERER must be 0 or 1'),
                (['VOXSHIFT_GUIDED_STEREO_RENDERER=1'], 'Guided stereo requires VOXSHIFT_STUDIO_RENDERER=0'),
                (['VOXSHIFT_STUDIO_RENDERER=0', 'VOXSHIFT_EXPERIMENTAL_FORMANT=1'],
                 'Studio formant research models require VOXSHIFT_STUDIO_RENDERER=1')):
            with self.subTest(definitions=definitions):
                result = subprocess.run([*compiler, *['-D' + d for d in definitions], *flags],
                                        input='#include "VoxShiftRenderer.h"\n',
                                        capture_output=True, text=True, timeout=60)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected, result.stderr)


if __name__ == '__main__':
    unittest.main()
