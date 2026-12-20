"""Behavioral gates for opt-in formant models, using actual compiled plugins.

Build the two research models and retain them in .sdk-tools/formant-models/.
These checks cover compatibility and signal safety, not reference fidelity.
"""
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'comparison'))
from candidate_host import DEFAULTS, render

SUFFIX = '.dylib' if sys.platform=='darwin' else '.dll' if sys.platform=='win32' else '.so'
MODELS = ROOT/'.sdk-tools/formant-models'
BASELINE = ROOT/'.sdk-tools'/('voxshift-formant-baseline'+SUFFIX)


@unittest.skipUnless(BASELINE.is_file() and all((MODELS/(m+SUFFIX)).is_file()
    for m in ('original','minimum-phase','psola')), 'Build and retain all three native research models first')
class FormantExperimentTests(unittest.TestCase):
    @staticmethod
    def audio(path, source, settings, rate=48000, block=128):
        return render(path, source, rate, block, {**DEFAULTS, **settings})[0]

    def test_default_model_preserves_released_audio(self):
        source=np.random.default_rng(20261220).normal(0,.08,(16000,2)).astype('float32')
        for settings in ({}, {'Formant':3}, {'Pitch':-7,'Formant':-3,'Drive':35,'Mix':55},
                         {'Mode':1,'Formant':6}, {'Mode':2}, {'Bypass':1}):
            np.testing.assert_array_equal(self.audio(BASELINE,source,settings),
                self.audio(MODELS/('original'+SUFFIX),source,settings))

    def test_research_models_preserve_neutral_and_other_pitch_modes(self):
        source=np.random.default_rng(19).normal(0,.08,(16000,2)).astype('float32')
        for model in ('minimum-phase','psola'):
            for settings in ({}, {'Pitch':5,'Formant':-3}, {'Pitch':-7,'Formant':6,'Drive':25},
                             {'Mode':1,'Formant':3}, {'Mode':2,'Formant':-6}, {'Mix':0,'Formant':3}):
                with self.subTest(model=model,settings=settings):
                    np.testing.assert_array_equal(self.audio(BASELINE,source,settings),
                        self.audio(MODELS/(model+SUFFIX),source,settings))

    def test_psola_block_independence_and_silent_channel(self):
        rate=48000;t=np.arange(rate)/rate
        left=(.2*np.sin(2*np.pi*220*t)).astype('float32')
        source=np.column_stack([left,np.zeros_like(left)])
        path=MODELS/('psola'+SUFFIX)
        a=self.audio(path,source,{'Formant':3},block=32)
        b=self.audio(path,source,{'Formant':3},block=512)
        np.testing.assert_array_equal(a,b)
        np.testing.assert_array_equal(a[:,1],0)
        self.assertTrue(np.isfinite(a).all())

    def test_psola_recovers_after_overwritten_history(self):
        rate=48000;t=np.arange(rate)/rate
        tone=(.2*np.sin(2*np.pi*220*t)).astype('float32')
        left=np.concatenate([tone,np.zeros(4*rate,dtype='float32'),tone])
        source=np.column_stack([left,-left])
        output=self.audio(MODELS/('psola'+SUFFIX),source,{'Formant':3})
        first=np.sqrt(np.mean(output[int(.5*rate):int(.9*rate),0]**2))
        resumed=np.sqrt(np.mean(output[5*rate+2048+int(.3*rate):5*rate+2048+int(.7*rate),0]**2))
        self.assertGreater(first,.01)
        self.assertGreater(resumed,.8*first)
        self.assertLess(resumed,1.2*first)
        self.assertTrue(np.isfinite(output).all())

    def test_psola_rate_extremes_remain_finite(self):
        for rate in (44100,96000):
            t=np.arange(int(.7*rate))/rate
            source=np.column_stack([.2*np.sin(2*np.pi*65*t),.1*np.sin(2*np.pi*330*t)]).astype('float32')
            for formant in (-12,12):
                output=self.audio(MODELS/('psola'+SUFFIX),source,{'Formant':formant},rate,32)
                self.assertTrue(np.isfinite(output).all())
                self.assertLess(float(np.max(np.abs(output))),4)
