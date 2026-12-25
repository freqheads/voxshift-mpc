"""Prepared source only: root runs guards/functional witness with matching shared28.

No package/pin or compiler policy is changed. A skipped shared API is no evidence
of qualification. Existing CXX/CXXFLAGS provide the coherent native SDK headers.
"""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

from dsp_lab.cpp import compare_programs,get_include

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'plugins/VoxShift/src'
POLICY=ROOT/'docs/validation/render-fft-trial-policy.json'
TRIALS={name:value['compile_definitions'] for name,value in json.loads(POLICY.read_text())['trials'].items()}
BASE=TRIALS['finite_only']


@unittest.skipUnless(shutil.which(os.environ.get('CXX','c++')),'C++17 compiler unavailable')
class RenderFftPolicyTests(unittest.TestCase):
    def compile(self,definitions,source,extra_flags=(),first_include=None):
        command=[os.environ.get('CXX','c++'),'-std=c++17','-O2','-Wall','-Wextra','-Werror','-pedantic',
            *shlex.split(os.environ.get('CXXFLAGS','')),'-I'+str(SOURCE)]
        if first_include is not None:command+=['-I'+str(first_include)]
        command+=['-I'+str(get_include()),*['-D'+key+'='+str(value) for key,value in definitions.items()],
                  *extra_flags,'-fsyntax-only','-x','c++','-']
        return subprocess.run(command,input=source,capture_output=True,text=True,timeout=120)

    def require_api(self,trial):
        header='runtime_finite_prepared_fft.hpp' if trial=='finite_only' else 'runtime_prepared_fft_bank.hpp'
        if not (get_include()/('dsp_lab/'+header)).is_file():
            self.skipTest('Matching explicitly installed shared28 API required; no implicit pin upgrade')

    def test_default_and_explicit_off_need_no_finite_api(self):
        source='''#include "CycleTransformPolicy.h"
#include "LowLatencyVoiceEngine.h"
#include <type_traits>
#include <utility>
template<class T,class=void>struct HasFinite:std::false_type{};
template<class T,class=void>struct HasBank:std::false_type{};
template<class T>struct HasBank<T,std::void_t<decltype(std::declval<const T&>().suspendedRenderFftBankStatistics())>>:std::true_type{};
template<class T>struct HasFinite<T,std::void_t<decltype(std::declval<const T&>().suspendedFiniteRenderFftStatistics())>>:std::true_type{};
static_assert(VOXSHIFT_RESEARCH_FINITE_RENDER_FFT==0&&VOXSHIFT_RESEARCH_RENDER_FFT_BANK==0,"both default off");
static_assert(!HasFinite<vox::CycleTransformPolicy>::value&&!HasFinite<vox::RealtimeEngine>::value&&!HasBank<vox::CycleTransformPolicy>::value&&!HasBank<vox::RealtimeEngine>::value,"no off-path statistics APIs");
int main(){vox::CycleTransformPolicy p;return p.prepared();}
'''
        with tempfile.TemporaryDirectory(prefix='voxshift-finite28-off-') as temporary:
            poison=Path(temporary)/'dsp_lab';poison.mkdir()
            for name in ('runtime_finite_prepared_fft.hpp','runtime_prepared_fft_bank.hpp'):
                (poison/name).write_text('#error Off_path_must_not_include_new_plan_API\n')
            for explicit in (False,True):
                definitions=dict(BASE,VOXSHIFT_RESEARCH_FINITE_RENDER_FFT=0,VOXSHIFT_RESEARCH_RENDER_FFT_BANK=0)
                if not explicit:
                    del definitions['VOXSHIFT_RESEARCH_FINITE_RENDER_FFT'];del definitions['VOXSHIFT_RESEARCH_RENDER_FFT_BANK']
                with self.subTest(explicit=explicit):
                    result=self.compile(definitions,source,first_include=Path(temporary))
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_opt_in_uses_shared_plan_and_by_value_suspended_stats(self):
        self.require_api('finite_only')
        self.require_api('bank_only')
        source='''#include "LowLatencyVoiceEngine.h"
#include <type_traits>
#include <utility>
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT
using Shared=dsp_lab::runtime::FinitePreparedRadix2FFT<8192,double>;
#define POLICY_GETTER suspendedFiniteRenderFftStatistics
#else
using Shared=dsp_lab::runtime::PreparedRadix2FFTBank<64,8192,double>;
#define POLICY_GETTER suspendedRenderFftBankStatistics
#endif
static_assert(std::is_same<vox::CycleTransformPolicy::AdaptivePlan,Shared>::value,"shared plan");
static_assert(std::is_same<decltype(std::declval<const vox::CycleTransformPolicy&>().POLICY_GETTER()),decltype(std::declval<const Shared&>().statistics())>::value,"actual by-value plan stats");
static_assert(std::is_same<decltype(std::declval<const vox::RealtimeEngine&>().POLICY_GETTER()),decltype(std::declval<const Shared&>().statistics())>::value,"forward actual plan stats");
int main(){vox::CycleTransformPolicy p;auto s=p.POLICY_GETTER();return int(s.rejectedCalls);}
'''
        for trial,definitions in TRIALS.items():
            with self.subTest(trial=trial):
                result=self.compile(definitions,source)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_rejects_unsupported_trial_compositions(self):
        self.require_api('finite_only')
        self.require_api('bank_only')
        for override in (
            {'VOXSHIFT_RESEARCH_FINITE_RENDER_FFT':2},{'VOXSHIFT_RESEARCH_RENDER_FFT_BANK':2},
            {'VOXSHIFT_RESEARCH_RENDER_FFT_BANK':1},
            {'VOXSHIFT_STUDIO_RENDERER':1},{'VOXSHIFT_GUIDED_STEREO_RENDERER':1},
            {'VOXSHIFT_RUNTIME_PROFILE':2},{'VOXSHIFT_RUNTIME_PROFILE':4},
            {'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT':0},{'VOXSHIFT_RESEARCH_CACHED_READ_SESSION':0},
            {'VOXSHIFT_RESEARCH_PITCH_BACKEND':0},{'VOXSHIFT_RESEARCH_PITCH_BACKEND':1},
            {'VOXSHIFT_RESEARCH_PITCH_BACKEND':3,'VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP':0},
            {'VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP':0},
        ):
            with self.subTest(override=override):
                result=self.compile(dict(BASE,**override),'#include "VoxShiftRuntimePolicy.h"\n#include "CycleTransformPolicy.h"\n')
                self.assertNotEqual(result.returncode,0)
                self.assertIn('Render_FFT',result.stdout+result.stderr)
        result=self.compile(BASE,'#include "CycleTransformPolicy.h"\n',extra_flags=('-ffast-math',))
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Render_FFT_policies_require_ordinary_FP_semantics',result.stdout+result.stderr)

    def test_actual_engine_usage_fallback_and_processing_allocation_witness(self):
        self.require_api('finite_only')
        self.require_api('bank_only')
        flags=['-std=c++17','-O2','-Wall','-Wextra','-pedantic',*shlex.split(os.environ.get('CXXFLAGS',''))]
        reference=dict(BASE,VOXSHIFT_RESEARCH_FINITE_RENDER_FFT=0,VOXSHIFT_RESEARCH_RENDER_FFT_BANK=0)
        for trial,definitions in TRIALS.items():
            with self.subTest(trial=trial):
                result=compare_programs(ROOT/'tests/render_fft_policy_probe.cpp',[SOURCE,get_include()],[SOURCE,get_include()],
                    compiler=os.environ.get('CXX','c++'),flags=flags+['-D'+key+'='+str(value) for key,value in reference.items()],
                    candidate_flags=flags+['-D'+key+'='+str(value) for key,value in definitions.items()],timeout=240)
                for row in result['variants']:
                    report=json.loads(row['stderr'].splitlines()[-1])
                    self.assertTrue(report['passed'],row['stderr'])
                # Cross-output bytes remain descriptive; frozen20 quality/pitch/callback gates are separate.



if __name__=='__main__':unittest.main()
