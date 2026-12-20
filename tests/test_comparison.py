"""Integration checks for the lossless adapter and physical-control mapping."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import unittest
import wave

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'comparison'))
from candidate_host import DEFAULTS, render
from run import CANDIDATE, reference_controls


class MappingTests(unittest.TestCase):
    def test_frozen_probe_bytes_survive_shared_library_upgrade(self):
        import voxshift_fixtures
        expected=json.loads((ROOT/'tests/fixtures/focus-v1-hashes.json').read_text())
        for name,digest in expected.items():
            self.assertEqual(hashlib.sha256(voxshift_fixtures.probe(name).tobytes()).hexdigest(),digest)

    def test_drive_and_modes_use_host_units(self):
        controls = reference_controls({**DEFAULTS, 'Drive': 25, 'Mode': 2, 'Link': 1})
        self.assertEqual(controls['drive'], 2.5)
        self.assertEqual(controls['shiftmode'], 'Robot')
        self.assertIs(controls['formantlink'], True)

    def test_unrepresentable_output_trim_rejected(self):
        with self.assertRaises(ValueError):
            reference_controls({**DEFAULTS, 'Output': -3})


@unittest.skipUnless(CANDIDATE.is_file(), 'Build the actual native plugin first')
class ActualPluginTests(unittest.TestCase):
    def test_raw_transport_preserves_neutral_impulse_and_delay(self):
        source = np.zeros((12000, 2), dtype='float32')
        source[1000] = [.125, -.25]
        with audio_workspace() as scratch:
            scratch = Path(scratch)
            config = {'plugin': str(CANDIDATE), 'rate': 48000, 'block': 37, 'controls': DEFAULTS}
            (scratch/'config.json').write_text(json.dumps(config))
            output = render_float32([sys.executable, ROOT/'comparison/candidate_host.py',
                                    scratch/'config.json', scratch/'manifest.json'], source)
            np.testing.assert_allclose(output[2048:], source[:-2048], atol=1e-7, rtol=0)
            self.assertEqual(int(np.argmax(np.abs(output[:, 0]))), 3048)
            np.testing.assert_allclose(output[:2048], 0, atol=1e-7, rtol=0)
            report = json.loads((scratch/'manifest.json').read_text())
            self.assertEqual(report['reported_latency_samples'], 2048)
            self.assertFalse(report['host_latency_compensation'])

    def test_matches_sdk_host_with_only_pcm16_export_rounding(self):
        rate = 48000
        t = np.arange(rate)/rate
        pcm = (.12*np.column_stack([np.sin(2*np.pi*220*t), np.sin(2*np.pi*330*t)])*32767).astype('<i2')
        source = pcm.astype('float32')/32768
        controls = {**DEFAULTS, 'Pitch': 7, 'Formant': -3, 'Drive': 25, 'Mix': 60}
        with audio_workspace() as scratch:
            scratch = Path(scratch)
            inp, out = scratch/'input.wav', scratch/'output.wav'
            with wave.open(str(inp), 'wb') as stream:
                stream.setparams((2, 2, rate, 0, 'NONE', 'not compressed'))
                stream.writeframes(pcm.tobytes())
            cmd = [ROOT/'.sdk-tools/host_sim', CANDIDATE, 'render', '--input', inp,
                   '--out', out, '--seconds', '1', '--sr', str(rate), '--block', '128']
            for key, value in controls.items():
                if key in ('Mode', 'Link', 'Bypass'):
                    value = {'Mode': ['Transpose', 'Quantize', 'Robot'],
                             'Link': ['Off', 'On'], 'Bypass': ['Off', 'On']}[key][value]
                cmd += ['--set', f'{key}={value}']
            subprocess.run([str(x) for x in cmd], check=True, capture_output=True)
            with wave.open(str(out), 'rb') as stream:
                expected = np.frombuffer(stream.readframes(stream.getnframes()), '<i2').reshape(-1, 2)/32768
            actual, _ = render(CANDIDATE, source, rate, 128, controls)
            self.assertLess(float(np.max(np.abs(expected-actual))), 4e-5)

    def test_rejects_invalid_control_before_rendering(self):
        with self.assertRaisesRegex(ValueError, 'Out-of-range'):
            render(CANDIDATE, np.zeros((1024, 2)), 48000, 128, {**DEFAULTS, 'Pitch': 13})


if __name__ == '__main__':
    unittest.main()
