"""Exact opt-in adaptive agreement memo streams; no CPU or audio claims."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import unittest

from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parents[1]
HEADER=ROOT/'plugins/VoxShift/src/AdaptiveVoiceTracker.h'
PROBE=ROOT/'tests/agreement_cents_memo_probe.cpp'
OPTIONS=None
BASE=['-std=c++17','-O2','-Wall','-Wextra','-Werror','-pedantic',
      '-DVOXSHIFT_STUDIO_RENDERER=0','-DVOXSHIFT_GUIDED_STEREO_RENDERER=0',
      '-DVOXSHIFT_RUNTIME_PROFILE=3','-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6',
      '-DVOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1','-DVOXSHIFT_RESEARCH_CACHED_READ_SESSION=1',
      '-DVOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1','-DVOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT=1']


class AgreementCentsMemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compiler=os.environ.get('CXX','c++')
        if not shutil.which(cls.compiler):raise unittest.SkipTest('C++17 compiler unavailable')
        cls.output=OPTIONS.output.resolve() if OPTIONS and OPTIONS.output else None
        if cls.output:
            cls.output.mkdir(parents=True,exist_ok=False)
            for source in [HEADER,PROBE,Path(__file__)]:shutil.copy2(source,cls.output/source.name)
        cls.record=dict(schema='voxshift-agreement-cents-memo-validation-v1',dsp_lab=toolchain(),
                        objective='Exact complete per-sample adaptive fields and all normalized curve values, macro0 versus1',
                        scope='Synthetic chronological tracker and private cents/lifecycle seam; no complete DSP/audio/CPU/hardware claim',
                        sources={str(p):sha256(p) for p in [HEADER,PROBE,Path(__file__)]},
                        value_contract='Stable RNE/denormal context; cache does not replay errno/FP exception flags',
                        prior_coverage_limit='Earlier candidate/confirmation counters did not prove that the chronological tick branch populated an agreement cache.',
                        positive_control='Only unseeded stream-local trackers count frames with any cache.hasValue after tick; memo must be positive and baseline zero. This witnesses branch use, not cache-hit count or performance.',
                        runs=[],guards=[])
        cls.save('plan.json')

    @classmethod
    def save(cls,name='result.json'):
        if cls.output:write_json(cls.output/name,cls.record)

    def test_exact_per_sample_fields_curves_and_boundaries(self):
        modes=['fz0','fz1'] if platform.machine().lower() in ['arm64','aarch64'] else ['fz0']
        for contraction in ['default','off']:
            for mode in modes:
                with self.subTest(contraction=contraction,mode=mode):
                    flags=[*BASE,*([] if contraction=='default' else ['-ffp-contract=off'])]
                    row=dict(contraction=contraction,mode=mode,flags=flags,status='prepared')
                    self.record['runs'].append(row);self.save()
                    try:
                        result=compare_programs(PROBE,[HEADER.parent,get_include()],[HEADER.parent,get_include()],
                            compiler=self.compiler,flags=[*flags,'-DVOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO=0'],
                            candidate_flags=[*flags,'-DVOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO=1'],arguments=[mode],timeout=120)
                    except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as error:
                        row.update(status='failure_retained',error=repr(error),argv=list(map(str,error.cmd)),
                                   stderr=str(getattr(error,'stderr',None)));self.save();raise
                    row.update(status='completed',result=result);self.save()
                    self.assertTrue(result['equal'],str(result['first_differing_byte']))
                    for variant in result['variants']:
                        metadata=json.loads(variant['stderr'].splitlines()[-1])
                        self.assertTrue(metadata['passed']);self.assertGreater(metadata['frames'],27000)
                        self.assertGreater(metadata['boundary_checks'],1000)
                        self.assertGreater(metadata['candidate_frames'],0);self.assertGreater(metadata['confirmed_frames'],0)
                        self.assertGreater(metadata['expiry_events'],0)
                        self.assertEqual(metadata['cache_lifecycle_checks']>0,variant['variant']=='candidate')
                        if variant['variant']=='candidate':
                            self.assertGreater(metadata['unseeded_stream_cache_frames'],0)
                        else:
                            self.assertEqual(metadata['unseeded_stream_cache_frames'],0)

    def test_invalid_macro_and_initial_composition_are_rejected(self):
        cases=[('2',BASE,'Agreement_cents_memo_requires_0_or_1'),
               ('1',[p for p in BASE if p!='-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6']+['-DVOXSHIFT_RESEARCH_PITCH_BACKEND=5'],
                'Agreement_cents_memo_first_trial_requires_profile3_blocked6'),
               ('1',[*BASE,'-ffast-math'],
                'Research_pitch_backend_requires_no_fast_math_or_finite_only_assumptions'),
               ('1',[*BASE,'-ffinite-math-only'],
                'Research_pitch_backend_requires_no_fast_math_or_finite_only_assumptions')]
        for value,flags,message in cases:
            with audio_workspace() as scratch:
                source=scratch/'guard.cpp';source.write_text('#include "AdaptiveVoiceTracker.h"\nint main(){}\n')
                argv=[self.compiler,*flags,'-DVOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO='+value,
                      '-I'+str(HEADER.parent),'-I'+str(get_include()),'-fsyntax-only',str(source)]
                result=subprocess.run(argv,capture_output=True,text=True,timeout=60)
                self.record['guards'].append(dict(value=value,argv=argv,returncode=result.returncode,stderr=result.stderr));self.save()
                self.assertNotEqual(result.returncode,0);self.assertIn(message,result.stderr)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path)
    OPTIONS,remaining=parser.parse_known_args()
    unittest.main(argv=[__file__,*remaining])
