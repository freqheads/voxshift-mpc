"""Build-selection/research-template contracts; discovery renders no audio."""
import hashlib
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import unittest
from unittest import mock

from dsp_lab.cpp import include_flags

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
import realtime_native


class SelectedRendererTemplate(unittest.TestCase):
    def test_runtime_live_engine_revision_keeps_exact_prior_wrapper(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        self.assertIn('AdaptiveRolling', current)
        previous = (ROOT / 'comparison/templates/VoxShift.pre-live-switch.cpp').read_text()
        self.assertEqual(hashlib.sha256(previous.encode()).hexdigest(),
                         'a81fe4131b93f1e570716a04b01b122efbd1e913a63bf28eb67c313db1c76ae9')
        self.assertEqual(realtime_native._research_pre_live_engine_wrapper_source(current), previous)
        self.assertEqual(realtime_native._research_pre_live_engine_wrapper_source(previous), previous)
        for project in (realtime_native._research_pre_mono_wrapper_source,
                        realtime_native.research_host_macro0_wrapper_source,
                        realtime_native.research_macro0_wrapper_source,
                        realtime_native.research_wrapper_source):
            with self.subTest(projection=project.__name__):
                self.assertEqual(project(current), project(previous))

    def test_unknown_runtime_live_engine_revision_is_rejected(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        self.assertIn('AdaptiveRolling', current)
        for changed in (current + '\n// Unreviewed runtime-Live source change.\n',
                        current.replace('AdaptiveRolling', 'UnreviewedAdaptiveRolling')):
            with self.subTest(revision=changed[-80:]), self.assertRaisesRegex(
                    ValueError, 'Unexpected runtime-Live engine wrapper revision'):
                realtime_native.research_wrapper_source(changed)

    def test_modified_pre_live_engine_freeze_is_rejected(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        self.assertIn('AdaptiveRolling', current)
        with mock.patch.object(Path, 'read_bytes', return_value=b'changed historical wrapper'):
            with self.assertRaisesRegex(ValueError, 'Pre-runtime-Live wrapper freeze changed'):
                realtime_native._research_pre_live_engine_wrapper_source(current)

    def test_known_mono_layout_recovers_exact_live_stereo_revision(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        stereo = realtime_native._research_pre_mono_wrapper_source(current)
        self.assertEqual(hashlib.sha256(stereo.encode()).hexdigest(),
                         '07d5682eb1fed33cb30010e7ad435d07e237490d975ba1c8a53ff740efc6607f')
        self.assertNotIn('processingChannels_', stereo)
        self.assertNotIn('prepareForChannels', stereo)
        self.assertIn('auto live=mpc::boolParam("live","Live",false);', stereo)
        self.assertEqual(realtime_native._research_pre_mono_wrapper_source(stereo), stereo)
        for project in (realtime_native.research_host_macro0_wrapper_source,
                        realtime_native.research_macro0_wrapper_source,
                        realtime_native.research_wrapper_source):
            with self.subTest(projection=project.__name__):
                self.assertEqual(project(current), project(stereo))

    def test_unknown_mono_layout_revision_is_rejected(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        for before, after in (
                ('unsigned processingChannels_=2;', 'unsigned processingChannels_=1;'),
                ('channels!=1&&channels!=2', 'channels!=1&&channels!=3'),
                ('prepareForChannels(sr,maxFrames,processingChannels_);',
                 'prepareForChannels(sr,maxFrames,2);')):
            self.assertEqual(current.count(before), 1)
            with self.subTest(anchor=before), self.assertRaises(ValueError):
                realtime_native.research_wrapper_source(current.replace(before, after))

    def test_selected_wrapper_preserves_frozen_research_template(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        historical = realtime_native.research_wrapper_source(current)
        # Original canonical wrapper used by the published077 native cohort.
        # An intentional wrapper revision requires an explicit new freeze.
        self.assertEqual(hashlib.sha256(historical.encode()).hexdigest(),
                         '7222ff903a1333705e1768b510ccaa81c4fb032136b2ad279b282d20c1d09d05')
        self.assertEqual(realtime_native.research_wrapper_source(historical), historical)

    def test_hybrid_macro_zero_projection_preserves_selected_wrapper(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        projected = realtime_native.research_macro0_wrapper_source(current)
        self.assertEqual(hashlib.sha256(projected.encode()).hexdigest(),
                         'fb6bcaa1684e6c576197c3e26675cc5869de1b5a501b2052f36e094cdee31dc9')
        self.assertNotIn('VOXSHIFT_HYBRID_ANALYSIS_WORKER', projected)
        self.assertEqual(realtime_native.research_macro0_wrapper_source(projected), projected)

    def test_host_profile_projection_preserves_twelve_hybrid_sections(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        projected = realtime_native.research_host_macro0_wrapper_source(current)
        self.assertEqual(hashlib.sha256(projected.encode()).hexdigest(),
                         '4ee9a188646c415c353f5267c58114b5d2e43e3b48674fe091a28d9d59e15e1d')
        self.assertEqual(projected.count('#if VOXSHIFT_HYBRID_ANALYSIS_WORKER\n'), 12)
        self.assertNotIn('VOXSHIFT_HOST_PROFILE', projected)
        self.assertEqual(realtime_native.research_host_macro0_wrapper_source(projected), projected)

    def test_unknown_host_profile_revision_is_rejected(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        for changed in (
                current.replace('#if VOXSHIFT_HOST_PROFILE\n', '#if VOXSHIFT_HOST_PROFILE || 1\n', 1),
                current.replace('#include "VoxShiftHostProfile.h"', '#if UNKNOWN_HOST_PROFILE\n#include "VoxShiftHostProfile.h"', 1),
                current + '\n// Outside the guarded host profile policy.\n'):
            with self.subTest(change=changed[-80:]), self.assertRaises(ValueError):
                realtime_native.research_wrapper_source(changed)

    def test_unknown_hybrid_wrapper_projection_is_rejected(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        for changed in (
                current.replace('#if VOXSHIFT_HYBRID_ANALYSIS_WORKER\n',
                                '#if VOXSHIFT_HYBRID_ANALYSIS_WORKER || 1\n', 1),
                current.replace('    enum class PitchAnalysisLifecycleStatus:unsigned {',
                                '#if UNKNOWN_HYBRID_REVISION\n    enum class PitchAnalysisLifecycleStatus:unsigned {', 1),
                current.replace('void prepare(double sr,int maxFrames)override{',
                                'void prepare(double sr,int changedFrames)override{', 1),
                current + '\n// Unknown change outside the opt-in policy.\n'):
            with self.subTest(change=changed[-80:]), self.assertRaises(ValueError):
                realtime_native.research_wrapper_source(changed)

    def test_unknown_selector_revision_is_rejected(self):
        current = (ROOT / 'plugins/VoxShift/src/VoxShift.cpp').read_text()
        for before, after in (
                ('voxshift_detail::prepareSelectedEngine(engine_,float(sr),channels);',
                 'voxshift_detail::anotherPreparation(engine_,float(sr),channels);'),
                ('voxshift_detail::declaredTailSamples', 'anotherTail'),
                ('voxshift_detail::SelectedEngine engine_;', 'AnotherEngine engine_;')):
            self.assertEqual(current.count(before), 1)
            with self.subTest(anchor=before), self.assertRaises(ValueError):
                realtime_native.research_wrapper_source(current.replace(before, after))


@unittest.skipUnless(shutil.which((shlex.split(os.environ.get('CXX', 'c++')) or [''])[0]),
                     'C++17 compiler unavailable')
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
