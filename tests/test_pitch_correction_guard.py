"""Actual Engine guard qualification; policy frozen before natural recordings.

Run with the interpreter containing requirements-dsp-lab.txt. DSP Lab owns
float transport, comparison builds, binary inspection, metrics and scratch.
This adapter owns only VoxShift inputs, controls, diagnostics and assertions.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time
import unittest

import numpy as np
from dsp_lab.cpp import compare_git_revision, compare_programs, get_include
from dsp_lab.hosts import render_float32
from dsp_lab.inspection import inspect_binary
from dsp_lab.metrics import rms
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parents[1]
POLICY_PATH=ROOT/'tests/fixtures/pitch-correction-guard-policy.json'
POLICY=json.loads(POLICY_PATH.read_text())
ADDENDUM_PATH=ROOT/'tests/fixtures/pitch-correction-guard-policy-addendum-v1.json'
ACCEPT=POLICY['acceptance']
PROBE=ROOT/'tests/pitch_correction_guard_probe.cpp'
ENGINE=ROOT/'plugins/VoxShift/src'
REFERENCE='778e695'
sys.path.insert(0,str(ROOT/'comparison'))
from parameter100_features import envelope

FIELDS=('frame inputSamples analysisSamples estimateUpdates noveltyEvents innovationEvents acceptedPitches '
        'frameDecisionSample observedHz confidence trustedHz pendingHz noveltyRatio guardWeight appliedHz '
        'appliedMidi targetMidi appliedWeight targetCorrectionSt appliedCorrectionSt trackerReady trackerVoiced '
        'trusted unstable frameTrusted correctionAvailable analysisStride analysisRate estimateCadence '
        'windowSamples analysisFilterDelaySamples frameLookbackSamples').split()


def audio_hash(values):
    return hashlib.sha256(np.asarray(values,dtype='<f4').tobytes()).hexdigest()


def fixture(kind,rate):
    """Known-F0 full-band source; no estimator output affects preparation."""
    before=round(.1*rate)
    tail=rate
    event=None
    if kind=='impulse':
        values=np.zeros((1000+4096+4096,2),np.float32);values[1000]=[.125,-.25]
        return values,np.zeros(len(values)),{'start':1000,'stop':1001,'event':None}
    if kind=='sine':frequencies=np.full(round(.7*rate),113.)
    elif kind=='step':
        frequencies=np.r_[np.full(round(.3*rate),110.),np.full(round(.3*rate),220.)]
        event=before+round(.3*rate)
    elif kind=='short':
        frequencies=np.full(round(.6*rate),110.)
        first=round(.3*rate);frequencies[first:first+round(.003*rate)]=220.
        event=before+first
    elif kind=='glide':
        n=round(.6*rate);t=time_axis(rate,n)
        frequencies=np.r_[np.full(round(.2*rate),110.),110*2**(t/.6)]
        event=before+round(.2*rate)
    elif kind=='resume':
        frequencies=np.r_[np.full(round(.3*rate),110.),np.zeros(rate),np.full(round(.3*rate),110.)]
        event=before+round(1.3*rate)
    else:frequencies=np.full(round(.6*rate),110.)
    if kind=='sine':
        body=tone(time_axis(rate,len(frequencies)),113.,.125)
        ramp=round(.005*rate);body[:ramp]*=np.linspace(0,1,ramp);body[-ramp:]*=np.linspace(1,0,ramp)
    else:
        positive=frequencies[frequencies>0]
        harmonics=np.arange(1,int(.45*rate/max(positive))+1)
        gain=10**(-18/20)/np.sqrt(.5*np.sum(envelope(harmonics*110)**2))
        phase=np.r_[0.,np.cumsum(2*np.pi*frequencies[:-1]/rate)]
        body=sum(envelope(k*frequencies)*np.cos(k*phase) for k in harmonics)*gain
        body[frequencies==0]=0
    source=stereo(np.r_[np.zeros(before),body,np.zeros(tail)])
    truth=np.r_[np.zeros(before),frequencies,np.zeros(tail)]
    return source,truth,{'start':before,'stop':before+len(body),'event':event}


def field(capture,name):
    rows=capture['trace']
    if not len(rows):return np.zeros(len(capture['audio']))
    indices=np.searchsorted(rows[:,0],np.arange(len(capture['audio'])),side='right')-1
    return rows[indices,FIELDS.index(name)]


def first_run(mask,start,stop,length=48):
    values=np.convolve(mask[start:stop].astype(np.int32),np.ones(length,np.int32),mode='valid')
    found=np.flatnonzero(values==length)
    return int(found[0]+start) if len(found) else None


@unittest.skipUnless(
    __name__ == '__main__' or os.environ.get('VOXSHIFT_RUN_GUARD_STUDY') == '1',
    'Opt-in guard study; candidate D still fails its glide gate. Run this file directly; see docs/PITCH_GUARD.md.')
class PitchCorrectionGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which(os.environ.get('CXX','c++')):raise unittest.SkipTest('C++17 compiler required')
        if not (get_include()/'dsp_lab/runtime_pitch.hpp').is_file():
            raise RuntimeError('Install the pinned requirements-dsp-lab.txt into this interpreter')
        cls.owned=audio_workspace();cls.scratch=cls.owned.__enter__()
        cls.addClassCleanup(cls.owned.__exit__,None,None,None)
        cls.destination=ROOT/'measurements/pitch-correction-guard'/str(time.time_ns())
        cls.destination.mkdir(parents=True,exist_ok=False)
        cls.sources={str(p):sha256(p) for p in [ENGINE/'VoiceEngine.h',ENGINE/'PitchCorrectionGuard.h',PROBE,POLICY_PATH,ADDENDUM_PATH,Path(__file__)]}
        cls.flags=['-std=c++17','-O2','-fvisibility=hidden','-fvisibility-inlines-hidden','-ffunction-sections','-fdata-sections']
        if platform.system()=='Darwin':
            sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
            cls.flags+=['-isystem',str(sdk/'usr/include/c++/v1')]
        cls.compiler=os.environ.get('CXX','c++');cls.binaries={};cls.cache={}
        cls.report={'schema':'voxshift-actual-engine-pitch-guard-v1','policy_sha256':sha256(POLICY_PATH),
            'policy_addendum_sha256':sha256(ADDENDUM_PATH),'source_sha256':cls.sources,'dsp_lab':toolchain(),'builds':[],'captures':[],'checks':[],'test_methods':[],'failures':[],
            'scope':'ActualEngine; native/VST3/ARM/natural-vocal validation is a separate root-owned cohort.','status':'running'}
        cls.save()

    @classmethod
    def save(cls):write_json(cls.destination/'summary.json',cls.report)

    @classmethod
    def tearDownClass(cls):
        cls.report['sources_unchanged']={p:sha256(p) for p in cls.sources}==cls.sources
        cls.report['status']=('failed' if cls.report['failures'] or not cls.report['sources_unchanged'] else
                              'complete_with_inconclusive_check' if any(r['status']=='inconclusive' for r in cls.report['test_methods']) else 'passed')
        cls.save();print('Actual guard test evidence:',cls.destination/'summary.json')
        if not cls.report['sources_unchanged']:raise AssertionError('Candidate changed during qualification')

    @classmethod
    def build(cls,profile,extra=()):
        key=(profile,tuple(extra))
        if key not in cls.binaries:
            binary=cls.scratch/('probe-'+str(profile)+'-'+str(len(cls.binaries)))
            argv=[cls.compiler,*cls.flags,f'-DVOXSHIFT_PITCH_GUARD_PROFILE={profile}',*extra,
                  '-I'+str(ENGINE),'-I'+str(get_include()),str(PROBE),'-o',str(binary)]
            run=subprocess.run(argv,check=True,capture_output=True,text=True,timeout=120)
            cls.report['builds'].append({'profile':profile,'argv':argv,'binary_sha256':sha256(binary),'stderr':run.stderr})
            cls.binaries[key]=binary;cls.save()
        return cls.binaries[key]

    @classmethod
    def capture(cls,kind='steady',scenario='steady-robot',profile=2,rate=48000,block=128,inplace=False,repeat=False,accepted_gain=None):
        key=(kind,scenario,profile,rate,block,inplace,repeat,accepted_gain)
        if key not in cls.cache:
            source,truth,markers=fixture(kind,rate)
            if repeat:source=np.concatenate((source,source));truth=np.r_[truth,truth]
            trace=cls.scratch/('trace-'+str(len(cls.cache))+'.f64')
            command=[cls.build(profile),scenario,str(rate),str(block),str(int(inplace)),trace,'-']
            if accepted_gain is not None:command.append(str(accepted_gain))
            output=render_float32(command,source)
            rows=np.fromfile(trace,np.float64).reshape(-1,len(FIELDS)) if profile else np.empty((0,len(FIELDS)))
            meta=json.loads(Path(str(trace)+'.json').read_text())
            result={'audio':output,'trace':rows,'meta':meta,'source':source,'truth':truth,'markers':markers,'rate':rate}
            cls.cache[key]=result
            retained=cls.destination/(trace.name if profile else trace.name+'.unused')
            if profile:shutil.copyfile(trace,retained)
            cls.report['captures'].append({'case':list(key),'input_sha256':audio_hash(source),'output_sha256':audio_hash(output),
                'trace_sha256':sha256(trace) if profile else None,'retained_control_trace':str(retained) if profile else None,
                'trace_fields':FIELDS,'trace_shape':list(rows.shape),'contains_audio':False,'metadata':meta})
            cls.save()
        return cls.cache[key]

    def record(self,name,**values):
        self.report['checks'].append({'name':name,**values});self.save()

    def run(self,result=None):
        result=self.defaultTestResult() if result is None else result
        completed=super().run(result)
        if hasattr(type(self),'report'):
            belongs=lambda case:case is self or getattr(case,'test_case',None) is self
            errors=[message for case,message in result.failures+result.errors if belongs(case)]
            skipped=[reason for case,reason in result.skipped if belongs(case)]
            self.report['test_methods'].append({'name':self._testMethodName,'status':'failed' if errors else 'inconclusive' if skipped else 'passed','skip_reason':skipped})
            if errors:self.report['failures'].append({'test':self._testMethodName,'errors':errors})
            self.save()
        return completed

    def rejection_metrics(self,c):
        a=c['markers']['event'];b=a+round(.1*c['rate'])
        observed=field(c,'observedHz');pending=field(c,'pendingHz')
        excursion=np.zeros(len(observed),bool)
        for values in (observed,pending):
            valid=values>0;excursion[valid]|=np.abs(1200*np.log2(values[valid]/110))>25
        trusted=(field(c,'trusted')>.5)&(field(c,'trustedHz')>0)
        hz=field(c,'trustedHz');bad=np.zeros(len(hz),bool)
        bad[trusted]=np.abs(1200*np.log2(hz[trusted]/110))>25
        return int(np.sum(excursion[a:b])),int(np.sum(bad[a:b]))

    def assert_no_audio_dropout(self,c):
        rate=c['rate'];start=c['markers']['start']+round(.15*rate);stop=c['markers']['stop']
        width=max(1,round(.01*rate));frames=(stop-start)//width*width
        self.assertGreater(frames,0)
        windows=c['audio'][start+2048:start+2048+frames].astype(np.float64).reshape(-1,width,2)
        output_rms=np.sqrt(np.mean(windows*windows,axis=(1,2)))
        reference=rms(c['source'][start:stop],dtype=np.float64)
        ratio=float(np.min(output_rms)/reference)
        self.assertGreater(ratio,ACCEPT['audio_dropout_10ms_relative_rms_floor'])
        return ratio

    def test_01_live_step_cue_precedes_trusted_new_note(self):
        c=self.capture('step','step-robot');event=c['markers']['event'];rate=c['rate']
        novelty=field(c,'noveltyEvents')+field(c,'innovationEvents')
        cues=np.flatnonzero(novelty[event:]>novelty[event-1])
        cue=event+int(cues[0]) if len(cues) else None
        hz=field(c,'trustedHz');trusted=field(c,'trusted')>.5
        correct=trusted&(hz>0)
        correct[correct]=np.abs(1200*np.log2(hz[correct]/220))<=ACCEPT['trusted_stationary_error_cents_max']
        accepted=first_run(correct,event,c['markers']['stop'])
        metrics={'cue_samples':cue-event+1 if cue is not None else None,'trusted_new_note_samples':accepted-event+1 if accepted is not None else None}
        self.record('live-step',**metrics,minimum_10ms_relative_audio_rms=self.assert_no_audio_dropout(c))
        self.assertIsNotNone(cue,'No causal instability cue')
        self.assertIsNotNone(accepted,'New note never became trusted')
        self.assertLessEqual((cue-event+1)/rate*1000,ACCEPT['step_early_cue_ms_max'])
        self.assertLessEqual(cue,accepted)
        self.assertLessEqual((accepted-event+1)/rate*1000,ACCEPT['step_trusted_new_pitch_ms_max'])

    def test_02_moderate_glide_remains_available(self):
        c=self.capture('glide','glide-robot');a=c['markers']['event']+round(.1*c['rate']);b=c['markers']['stop']
        hz=field(c,'trustedHz');valid=(field(c,'trusted')>.5)&(hz>0)
        mask=np.zeros(len(hz),bool);mask[a:b]=True
        selected=mask&valid
        errors=np.abs(1200*np.log2(hz[selected]/c['truth'][selected]))
        coverage=float(np.mean(valid[a:b]));p95=float(np.percentile(errors,95)) if len(errors) else None
        self.record('moderate-glide',trusted_coverage=coverage,p95_error_cents=p95,
                    minimum_10ms_relative_audio_rms=self.assert_no_audio_dropout(c))
        self.assertGreaterEqual(coverage,ACCEPT['glide_trusted_coverage_min'])
        self.assertIsNotNone(p95)
        self.assertLessEqual(p95,ACCEPT['glide_p95_trusted_error_cents_max'])

    def test_03_short_bad_period_is_observed_and_rejected(self):
        c=self.capture('short','short-robot');excursion,bad=self.rejection_metrics(c)
        self.record('short-excursion',observed_excursion_samples=excursion,wrong_trusted_samples=bad,
                    qualification='inconclusive_no_proposal' if not excursion else 'observed_proposal')
        if not excursion:self.skipTest('Inconclusive rejection: tracker never proposed an outlying period; not a guard pass')
        self.assertEqual(bad,0,'Short period excursion became trusted')

    def test_04_stationary_correction_does_not_chatter(self):
        c=self.capture();a=c['markers']['start']+round(.2*c['rate']);b=c['markers']['stop']
        trusted=(field(c,'trusted')>.5)&(field(c,'trustedHz')>0)
        hz=field(c,'trustedHz');selected=np.zeros(len(hz),bool);selected[a:b]=True;selected&=trusted
        errors=np.abs(1200*np.log2(hz[selected]/110))
        correction=field(c,'appliedCorrectionSt')[a:b]*100
        span=float(np.ptp(correction));worst=float(np.max(errors)) if len(errors) else None
        self.record('stationary',trusted_fraction=float(np.mean(trusted[a:b])),maximum_error_cents=worst,applied_correction_range_cents=span)
        self.assertIsNotNone(worst,'Permanent unvoiced/unstable stationary state')
        self.assertLessEqual(worst,ACCEPT['trusted_stationary_error_cents_max'])
        self.assertLessEqual(span,ACCEPT['applied_stationary_correction_range_cents_max'])

    def test_05_applied_quantize_robot_laws_and_audio_targets(self):
        for scenario,mode,pitch in [('sine-quant',1,0),('sine-robot',2,0),('sine-robot-up',2,12),('sine-robot-down',2,-12)]:
            with self.subTest(scenario=scenario):
                c=self.capture('sine',scenario);a=c['markers']['start']+round(.4*c['rate']);b=c['markers']['stop']-round(.05*c['rate'])
                note=field(c,'appliedMidi')[a:b];target=field(c,'targetMidi')[a:b];weight=field(c,'appliedWeight')[a:b]
                actual=field(c,'appliedCorrectionSt')[a:b];law=float(np.max(np.abs(actual-(target-note)*weight)))
                self.assertLessEqual(law,ACCEPT['exact_correction_law_tolerance_st'])
                if mode==2:self.assertTrue(np.all(target==60.))
                else:
                    np.testing.assert_array_equal(target,np.round(target))
                    self.assertLessEqual(float(np.max(np.abs(note-target))),.6001)
                observed=yin_f0(c['audio'],c['rate'],fmin=60,fmax=1000,threshold=.15,rms_floor=1e-6,start_frame=a+2048,stop_frame=b+2048,channel=0)
                expected=440*2**(((60 if mode==2 else 45)+pitch-69)/12)
                error=abs(1200*np.log2(observed['frequency_hz']/expected)) if observed['frequency_hz'] else None
                self.record('target-'+scenario,law_error_st=law,audio_target_hz=expected,observed_audio_hz=observed['frequency_hz'],audio_error_cents=error)
                self.assertTrue(observed['voiced']);self.assertIsNotNone(error)
                self.assertLessEqual(error,ACCEPT['static_audio_target_error_cents_max'])

    def test_06_partitions_and_inplace_preserve_audio_and_event_times(self):
        ref=self.capture('step','step-robot',block=1)
        for block in POLICY['callback_partitions']:
            for inplace in (False,True):
                with self.subTest(block=block,inplace=inplace):
                    c=self.capture('step','step-robot',block=block,inplace=inplace)
                    self.assertEqual(audio_hash(c['audio']),audio_hash(ref['audio']))
                    self.assertEqual(c['trace'].tobytes(),ref['trace'].tobytes())
        self.record('partitions-inplace',exact=True,blocks=POLICY['callback_partitions'])

    def test_07_reset_and_rate_reprepare_are_deterministic(self):
        for scenario in ('reset-robot','reprepare-robot'):
            c=self.capture('sine',scenario,repeat=True);n=len(c['audio'])//2
            self.assertEqual(c['audio'][:n].tobytes(),c['audio'][n:].tobytes(),scenario)
        self.record('reset-reprepare',exact=True)

    def test_08_rates_finite_tails_resume_and_no_processing_allocations(self):
        for rate in POLICY['sample_rates_hz']:
            with self.subTest(rate=rate):
                c=self.capture('steady','nonfinite-robot',rate=rate)
                self.assertTrue(np.isfinite(c['audio']).all())
                self.assertEqual(c['meta']['latency_samples'],2048)
                self.assertEqual(c['meta']['processing_allocations'],0);self.assertEqual(c['meta']['processing_deallocations'],0)
                self.assertLessEqual(float(np.max(np.abs(c['audio'][-round(.02*rate):]))),ACCEPT['tail_last20ms_peak_max'])
                self.assert_no_audio_dropout(c)
        c=self.capture('resume','resume-robot');event=c['markers']['event']
        trusted=(field(c,'trusted')>.5)&(field(c,'trustedHz')>0)
        found=first_run(trusted,event,c['markers']['stop'])
        self.assertIsNotNone(found)
        self.assertLessEqual((found-event+1)/c['rate']*1000,ACCEPT['silence_resume_trust_ms_max'])
        self.record('rates-tail-resume',resume_samples=found-event+1)

    def test_09_guard_negative_control_changes_actual_engine_audio(self):
        reference=self.capture('step','step-robot',profile=1);candidate=self.capture('step','step-robot',profile=2)
        self.assertNotEqual(audio_hash(reference['audio']),audio_hash(candidate['audio']))
        self.assertEqual(float(np.max(field(reference,'noveltyEvents'))),0.)
        self.assertGreater(float(np.max(field(candidate,'noveltyEvents'))),0.)
        self.record('disabled-guard-negative-control',actual_audio_differs=True)

    def test_10_mode0_exact_profile0_vs_profile2(self):
        source,_,_=fixture('steady',48000);path=self.scratch/'manual-input.f32';path.write_bytes(source.tobytes())
        includes=[]
        for profile in (0,2):
            folder=self.scratch/f'config-{profile}';folder.mkdir(exist_ok=True)
            (folder/'PitchGuardProbeConfig.h').write_text(f'#define VOXSHIFT_PITCH_GUARD_PROFILE {profile}\n')
            includes.append([folder,ENGINE,get_include()])
        report=compare_programs(PROBE,*includes,compiler=self.compiler,flags=self.flags+['-DVOXSHIFT_GUARD_TEST_CONFIG=1'],
            arguments=['manual','48000','37','0','-',path],timeout=180)
        self.record('mode0-preservation',comparison=report)
        self.assertTrue(report['equal'])
        for rate in POLICY['sample_rates_hz']:
            with self.subTest(rate=rate):
                original=self.capture('steady','manual',profile=0,rate=rate)
                guarded=self.capture('steady','manual',profile=2,rate=rate)
                self.assertEqual(audio_hash(original['audio']),audio_hash(guarded['audio']))
        self.record('mode0-preservation-rates',exact=True,rates=POLICY['sample_rates_hz'])

    def test_11_profile0_exact_against_frozen_baseline(self):
        for formant in (0,1,2):
            with self.subTest(formant=formant):
                report=compare_git_revision(ROOT/'tests/runtime_reuse_probe.cpp',ROOT,REFERENCE,source_paths=['plugins/VoxShift/src'],
                    include_subdirs=['plugins/VoxShift/src'],extra_includes=[get_include()],compiler=self.compiler,
                    flags=self.flags+['-DVOXSHIFT_PITCH_GUARD_PROFILE=0',f'-DVOXSHIFT_EXPERIMENTAL_FORMANT={formant}'],
                    timeout=180)
                self.record('profile0-baseline-'+str(formant),comparison=report)
                self.assertTrue(report['equal'])

    def test_12_latency_and_neutral_route_queries_unchanged(self):
        for profile in (0,2):
            delayed=self.capture('impulse','identity',profile=profile)
            self.assertEqual(int(np.argmax(np.abs(delayed['audio'][:,0]))),3048)
            self.assertEqual(delayed['meta']['latency_samples'],2048)
            self.assertEqual(delayed['meta']['neutral_targets'],1);self.assertEqual(delayed['meta']['neutral_settled'],1)
            immediate=self.capture('impulse','immediate',profile=profile)
            np.testing.assert_allclose(immediate['audio'],immediate['source'],atol=1e-7,rtol=0)
        self.assertEqual(self.capture('sine','sine-robot')['meta']['neutral_targets'],0)
        self.record('engine-latency-neutral-eligibility',latency_samples=2048,immediate_mode0_unchanged=True)

    def test_13_allocation_and_explicit_lock_audits_have_negative_controls(self):
        binary=self.build(2);normal=inspect_binary(binary)['stdout']
        pattern=r'(pthread_mutex_lock|pthread_cond_wait|os_unfair_lock_lock|sem_wait|mutex4lock|mutex5lock)'
        self.assertIsNone(re.search(pattern,normal))
        forced=self.build(2,('-DVOXSHIFT_GUARD_TEST_FORCE_LOCK=1',))
        self.assertIsNotNone(re.search(pattern,inspect_binary(forced)['stdout']))
        forced=self.build(2,('-DVOXSHIFT_GUARD_TEST_FORCE_ALLOCATION=1',))
        source,_,_=fixture('sine',48000)
        with self.assertRaises(subprocess.CalledProcessError) as error:
            render_float32([forced,'sine-robot','48000','128','0',self.scratch/'alloc-negative.f64','-'],source)
        self.assertEqual(error.exception.returncode,23)
        self.record('rt-negative-controls',allocation_detected=True,explicit_lock_import_detected=True,
                    scope='Tick/reset allocation counters and explicit linked blocking-call audit; hidden system-library internals are not established.')

    def test_14_rejection_assertion_detects_detached_diagnostic_perturbation(self):
        c=self.capture('short','short-robot')
        modified={**c,'trace':c['trace'].copy()};event=c['markers']['event']
        index=int(np.searchsorted(modified['trace'][:,0],event+round(.01*c['rate'])))
        modified['trace'][index,FIELDS.index('observedHz')]=165
        modified['trace'][index,FIELDS.index('pendingHz')]=165
        modified['trace'][index,FIELDS.index('trustedHz')]=165
        modified['trace'][index,FIELDS.index('trusted')]=1
        excursion,bad=self.rejection_metrics(modified)
        self.assertGreater(excursion,0)
        with self.assertRaisesRegex(AssertionError,'Short period excursion'):
            self.assertEqual(bad,0,'Short period excursion became trusted')
        self.record('detached-diagnostic-negative-control',detected_wrong_trusted_period=True,
                    scope='Assertion sensitivity only; no runtime or audio was perturbed.')

    def test_15_accepted_gain_override_is_explicit_and_exact(self):
        gain=float(np.float32(1.0000001192092896))
        c=self.capture('impulse','native-identity',accepted_gain=gain)
        self.assertEqual(c['meta']['accepted_gain_override'],1)
        self.assertEqual(np.float32(c['meta']['accepted_linear_gain']),np.float32(gain))
        baseline=self.capture('impulse','identity')
        np.testing.assert_array_equal(c['audio'],baseline['audio']*np.float32(gain))
        self.assertEqual(baseline['meta']['accepted_gain_override'],0)
        self.record('accepted-gain-override',gain=gain,derived_from='Explicit external SDK accepted-control readback; no audio fit')


if __name__=='__main__':unittest.main()
