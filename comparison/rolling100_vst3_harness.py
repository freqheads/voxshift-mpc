"""Build and host a frozen VoxShift rolling VST3 beside its native processor.

This plugin adapter composes the SDK builder, desktop CMake adapter, DSP Lab
host/transport/provenance and the existing VoxShift actual-host assertions.
It never installs a plugin or changes the canonical processor selection.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import unittest
from types import SimpleNamespace

import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.hosts import load_plugin
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
CORE = '35b1834148c4a2e87a3d44b5e06a2a6619b1d2f12fd301c99280a4bfab34e76d'
DEFAULT_WRAPPER = '401f06bc985b1bf0d68034454e0fa8adbe5daa1fbc0d29837f11b087da341fc3'


def runtime():
    identity = toolchain()
    if identity.get('editable_install') or identity.get('source_commit') != PIN:
        raise ValueError('Published noneditable efad DSP Lab is required')
    return identity


def tree_hashes(folder):
    return {str(p.relative_to(folder)): sha256(p) for p in sorted(folder.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare(output, archived_project, candidate_freeze):
    package = runtime()
    declared = json.loads(candidate_freeze.read_text())
    settings = declared['policy']['profile']
    expected = dict(maxCaptureIntervalMs=1, modelGainTimeSeconds=.00035,
        minimumPitchWindowPeriods=1, maximumFormantSemitones=24,
        initializePitchFromFirstEstimate=True, invalidateModelOnUnvoiced=True,
        adaptivePitchAnalysis=True, allowProvisionalPitch=True,
        analysisReference='stableEnergyChannel', stabilizeTargetPhase=False,
        scaleSourcePhaseResiduals=False, envelopeProfile='r4SignificantLines',
        cycleTransformMode='adaptiveSourceOversampled')
    if settings != expected or sha256(archived_project/'src/LowLatencyVoiceEngine.h') != CORE:
        raise ValueError('Use the declared archived035b source-origin R4 candidate')
    if sha256(archived_project/'src/VoxShift.cpp') != DEFAULT_WRAPPER:
        raise ValueError('Use the preserved observer-v1 default generated wrapper')
    for name, expected_hash in declared['frozen_headers'].items():
        # This detached experiment is not included by RealtimeEngine. The
        # campaign intentionally keeps its separately evolving source/evidence.
        if name == 'InnovationFormantPolicy.h':
            continue
        if sha256(archived_project/'src'/name) != expected_hash:
            raise ValueError('Archived candidate dependency changed: '+name)
    output.mkdir(parents=True, exist_ok=False)
    snapshot = output/'snapshot'
    snapshot.mkdir()
    for name in ('desktop', 'framework', 'scripts'):
        shutil.copytree(ROOT/name, snapshot/name,
                        ignore=shutil.ignore_patterns('build', '__pycache__', '.DS_Store'))
    for name in ('LICENSE', 'VERSION', 'requirements-dsp-lab.txt'):
        shutil.copyfile(ROOT/name, snapshot/name)
    # The independent host assertions retain their original Studio source.
    (snapshot/'tests').mkdir()
    shutil.copyfile(ROOT/'tests/test_vst3_host.py', snapshot/'tests/test_vst3_host.py')
    shutil.copytree(ROOT/'comparison', snapshot/'comparison',
                    ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
    project = snapshot/'plugins/VoxShift'
    project.parent.mkdir()
    shutil.copytree(archived_project, project)
    wrapper = project/'src/VoxShift.cpp'
    original = wrapper.read_text()
    before = 'engine_.prepare(float(sr));setLatency(engine_.latencySamples());'
    if original.count(before) != 1:
        raise ValueError('Archived wrapper prepare anchor changed')
    # Plugin-owned complete setup assignment, no new generic source generator.
    setup = '''vox::RealtimeSettings realtimeSettings;
        realtimeSettings.maxCaptureIntervalMs=1.;
        realtimeSettings.modelGainTimeSeconds=.00035;
        realtimeSettings.minimumPitchWindowPeriods=1.;
        realtimeSettings.maximumFormantSemitones=24.;
        realtimeSettings.initializePitchFromFirstEstimate=true;
        realtimeSettings.invalidateModelOnUnvoiced=true;
        realtimeSettings.adaptivePitchAnalysis=true;
        realtimeSettings.allowProvisionalPitch=true;
        realtimeSettings.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;
        realtimeSettings.stabilizeTargetPhase=false;
        realtimeSettings.scaleSourcePhaseResiduals=false;
        realtimeSettings.envelopeProfile=vox::CycleEnvelopeProfile::r4SignificantLines;
        realtimeSettings.cycleTransformMode=vox::CycleTransformMode::adaptiveSourceOversampled;
        engine_.prepare(float(sr),realtimeSettings);setLatency(engine_.latencySamples());'''
    wrapper.write_text(original.replace(before, setup))
    shutil.copyfile(candidate_freeze, output/'candidate-freeze.json')
    shutil.copyfile(__file__, output/'rolling100_vst3_harness.py')
    source = tree_hashes(snapshot)
    policy = {'schema':'voxshift-rolling100-vst3-harness-freeze-v1',
        'objective':'Actual frozen rolling native/VST3 format interoperability, controls, state, mono/stereo and zero reported/output-queue latency; no sound/response/CPU/production qualification.',
        'profile':settings, 'core_sha256':CORE, 'archived_default_wrapper_sha256':DEFAULT_WRAPPER,
        'wrapper_change':'Replace exactly one default prepare expression with explicit complete056 source-origin R4 setup; retain original observer-v1 only to match desktop independent-oracle symbol isolation.',
        'candidate_freeze_sha256':sha256(candidate_freeze), 'dsp_lab':package,
        'source_sha256':source, 'driver_sha256':sha256(Path(__file__)),
        'runtime_headers_sha256':tree_hashes(get_include()),
        'gates':{'native_vst3_full_float32_bytes':'exact, offset0, no gain/delay/phase/polarity fitting or compensation',
                 'reported_latency_samples':0, 'impulse_bypass_peak_frame':0,
                 'native_parameter_count':13, 'desktop_audio_parameter_count':8,
                 'static_rates':[44100,48000,96000], 'static_block':128,
                 'static_cases':['neutral','pitch','formant-down','formant-up','quantize','robot','drive','dry','bypass']},
        'limits':['Frozen035b candidate lacks later060 conflict repair and planned spline changes.',
                  'Known pitch/envelope/level/response failures remain separate evidence; no private material or listening.',
                  'Studio2048 tests/source remain untouched; this new zero-queue cohort uses its own explicit contract.',
                  'No plugin install, user DAW/device restart, hardware execution, CPU timing or release.']}
    write_json(output/'freeze.json',policy)
    return policy


def verify_sources(output, freeze, *, allow_build_artifacts=False):
    snapshot=output/'snapshot'
    actual=({name:sha256(snapshot/name) for name in freeze['source_sha256']}
            if allow_build_artifacts else tree_hashes(snapshot))
    if actual != freeze['source_sha256']:
        raise ValueError('Frozen source tree changed; use a fresh preparation')
    if tree_hashes(get_include()) != freeze['runtime_headers_sha256']:
        raise ValueError('Installed runtime headers changed')


def check(output):
    """Validate retained source/runtime and the exact built artifacts, no render."""
    freeze=json.loads((output/'freeze.json').read_text());runtime()
    verify_sources(output,freeze,allow_build_artifacts=True)
    built=json.loads((output/'build.json').read_text())
    snapshot=output/'snapshot'
    native=snapshot/'plugins/VoxShift/build/native/voxshift.dylib'
    bundle=snapshot/'desktop/build/VoxShift_artefacts/Release/VST3/VoxShift.vst3'
    if built['status']!='passed' or sha256(native)!=built['native_sha256']:
        raise ValueError('Native artifact differs from completed build')
    if bundle_hashes(bundle)!=built['bundle_hashes']:
        raise ValueError('VST3 bundle differs from completed build')
    return {'source_paths_checked':len(freeze['source_sha256']),
            'runtime_headers_checked':len(freeze['runtime_headers_sha256']),
            'source_runtime_unchanged':True,'native_unchanged':True,'vst3_bundle_unchanged':True}


def build(output, juce, cmake, ctest):
    freeze = json.loads((output/'freeze.json').read_text())
    runtime(); verify_sources(output, freeze)
    snapshot=output/'snapshot'; project=snapshot/'plugins/VoxShift'
    sys.path.insert(0,str(snapshot/'scripts'))
    sdk=load(snapshot/'scripts/build.py','rolling062_sdk')
    args=SimpleNamespace(toolchain='gcc',native_toolchain='system',zig=None,
        debug=False,define=['VOXSHIFT_PITCH_GUARD_PROFILE=0','VOXSHIFT_PITCH_GUARD_VOICE_BAND=1'],
        mac_sign='auto',win_sign='auto')
    builder=sdk.Builder(args,str(project),json.loads((project/'plugin.json').read_text()))
    native=project/'build/native/voxshift.dylib';native.parent.mkdir(parents=True)
    commands=[]; old=builder.compile
    def record(label,argv,destination,*a,**kw):
        commands.append({'label':label,'argv':list(map(str,argv))})
        return old(label,argv,destination,*a,**kw)
    builder.compile=record
    if not builder.build_native(str(native)):
        raise RuntimeError('Native SDK build failed')
    directory=snapshot/'desktop/build'
    env=dict(os.environ)
    sdk_path=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
    env['CPLUS_INCLUDE_PATH']=str(sdk_path/'usr/include/c++/v1')
    steps=[('configure',[str(cmake),'-S',str(snapshot/'desktop'),'-B',str(directory),
        '-DJUCE_DIR='+str(juce),'-DPython3_EXECUTABLE='+sys.executable,
        '-DVOXSHIFT_PROCESSOR_SOURCE='+str(project/'src/VoxShift.cpp'),'-DCMAKE_BUILD_TYPE=Release']),
        ('build',[str(cmake),'--build',str(directory),'--config','Release',
         '--target','VoxShift_VST3','VoxShiftAdapterTests','--parallel','2']),
        ('adapter-tests',[str(ctest),'--test-dir',str(directory),'-C','Release','--output-on-failure'])]
    report={'schema':'voxshift-rolling100-vst3-build-v1','status':'running','native_commands':commands,
        'freeze_sha256':sha256(output/'freeze.json'),'native_sha256':sha256(native),
        'compiler':subprocess.check_output(['/usr/bin/c++','--version'],text=True),
        'juce_revision':subprocess.check_output(['git','-C',str(juce),'rev-parse','HEAD'],text=True).strip(),'steps':[]}
    write_json(output/'build.json',report)
    for label,argv in steps:
        with (output/(label+'.log')).open('w') as log:
            run=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,env=env,timeout=1200)
        report['steps'].append({'label':label,'argv':argv,'returncode':run.returncode,
            'log_sha256':sha256(output/(label+'.log'))})
        write_json(output/'build.json',report)
        if run.returncode:raise RuntimeError(label+' failed; original log retained')
    report['status']='passed'
    report['bundle_hashes']=bundle_hashes(directory/'VoxShift_artefacts/Release/VST3/VoxShift.vst3')
    write_json(output/'build.json',report)


def host(output):
    freeze=json.loads((output/'freeze.json').read_text());runtime()
    check(output)
    snapshot=output/'snapshot'
    sys.path.insert(0,str(snapshot/'comparison'))
    legacy=load(snapshot/'tests/test_vst3_host.py','rolling062_legacy_host')
    from candidate_host import render as render_native
    class RollingHost(legacy.VST3Host):
        @classmethod
        def setUpClass(cls):
            cls.destination=output/'host';cls.destination.mkdir(exist_ok=False)
            cls.bundle_identity=bundle_hashes(legacy.BUNDLE);cls.native_identity=sha256(legacy.NATIVE)
            cls.report={'schema':'voxshift-rolling100-062-actual-vst3-host-v1','status':'running',
                'freeze_sha256':sha256(output/'freeze.json'),'dsp_lab':toolchain(),
                'native_sha256':cls.native_identity,'bundle_hashes':cls.bundle_identity,
                'acceptance':freeze['gates'],'scope':freeze['objective'],
                'checks':[],'failures':[],'test_methods':[]}
            cls.save()
        def host_audio(self,plugin,source,rate,block,*,reset=False):
            actual=np.asarray(plugin(source.T.copy(),rate,buffer_size=block,reset=reset),dtype=np.float32).T.copy()
            self.assertEqual(actual.shape,source.shape);self.assertTrue(np.isfinite(actual).all())
            self.assertEqual(plugin.reported_latency_samples,0)
            return actual
        def compare_case(self,name,source,rate,block,normalized,program=0):
            accepted=legacy.linked_snapshot(normalized)
            plugin,delivered=self.load(normalized,program)
            actual=self.host_audio(plugin,source,rate,block)
            expected,native=render_native(legacy.NATIVE,source,rate,block,legacy.native_controls(accepted),
                program=program,control_order=legacy.CONTROL_ORDER,latency_policy='native')
            readback={k:native['readback'][p[0]]['normalized'] for k,p in zip(legacy.HOST_KEYS,legacy.PARAMETERS)}
            row={'case':name,'rate':rate,'block':block,'frames':len(source),'program':program,
                'input_sha256':legacy.audio_hash(source),'native_sha256':legacy.audio_hash(expected),
                'vst3_sha256':legacy.audio_hash(actual),'vst3_normalized':delivered,
                'native_normalized':readback,'native_latency':native['reported_latency_samples'],
                'vst3_latency':int(plugin.reported_latency_samples),'native_parameter_ids':len(native['ui_snapshot']),
                'exact':legacy.raw_bytes(actual)==legacy.raw_bytes(expected),
                'max_abs_error':float(np.max(np.abs(actual.astype(np.float64)-expected)))}
            self.report['checks'].append(row);self.save()
            self.assertEqual(readback,delivered);self.assertEqual(native['reported_latency_samples'],0)
            self.assertEqual(len(native['ui_snapshot']),13)
            if not row['exact']:
                with audio_workspace() as scratch:
                    failure=self.destination/(name+'-'+str(rate)+'-failure');failure.mkdir()
                    (failure/'native.f32').write_bytes(legacy.raw_bytes(expected))
                    (failure/'vst3.f32').write_bytes(legacy.raw_bytes(actual))
            self.assertTrue(row['exact'],'Unfitted actual native/export output differs')
            return actual
        def test_01_static_actual_exported_vst3_matches_native(self):
            for rate in freeze['gates']['static_rates']:
                source=legacy.fixture(rate)
                for name,settings in legacy.CASES.items():
                    self.compare_case(name,source,rate,128,legacy.normalized_controls({**legacy.DEFAULTS,**settings}))
        def test_02_actual_host_reports_and_preserves_latency(self):
            source=np.zeros((8192,2),np.float32);source[0]=(.25,-.125)
            neutral=self.compare_case('neutral-impulse',source,48000,128,legacy.normalized_controls(legacy.DEFAULTS))
            dry=self.compare_case('bypassed-impulse',source,48000,128,
                legacy.normalized_controls({**legacy.DEFAULTS,'Mix':0,'Bypass':1}))
            self.assertEqual(int(np.argmax(np.abs(neutral[:,0]))),0)
            self.assertEqual(legacy.raw_bytes(dry),legacy.raw_bytes(source))
            self.report['checks'].append({'case':'analytic-zero-queue-impulse','exact':True,
                'neutral_peak_frames':[int(np.argmax(abs(neutral[:,i]))) for i in range(2)],
                'bypass_exact_input':True,'reported_latency_samples':0});self.save()
        def test_06_actual_host_mono_negotiation_matches_duplicated_native_left(self):
            mono=legacy.fixture(48000)[:,:1].copy();duplicated=np.repeat(mono,2,axis=1)
            controls=legacy.normalized_controls({**legacy.DEFAULTS,'Pitch':-7,'Formant':3,'Drive':15,'Mix':72})
            plugin,delivered=self.load(controls)
            actual=self.host_audio(plugin,mono,48000,128)
            expected,native=render_native(legacy.NATIVE,duplicated,48000,128,legacy.native_controls(controls),
                control_order=legacy.CONTROL_ORDER,latency_policy='native')
            self.assertEqual(legacy.raw_bytes(actual),legacy.raw_bytes(expected[:,:1]))
            self.report['checks'].append({'case':'actual-host-mono','exact':True,
                'input_channels':1,'output_channels':1,'vst3_sha256':legacy.audio_hash(actual),
                'native_left_sha256':legacy.audio_hash(expected[:,:1]),'latency_samples':0});self.save()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(RollingHost))
    return result.wasSuccessful() and result.testsRun == 5 and not result.skipped


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p.add_argument('--archived-project',type=Path,required=True);p.add_argument('--candidate-freeze',type=Path,required=True)
    p=sub.add_parser('build');p.add_argument('--output',type=Path,required=True)
    p.add_argument('--juce',type=Path,required=True);p.add_argument('--cmake',type=Path,required=True)
    p.add_argument('--ctest',type=Path,required=True)
    p=sub.add_parser('host');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('check');p.add_argument('--output',type=Path,required=True)
    a=parser.parse_args()
    if a.action=='prepare':prepare(a.output.resolve(),a.archived_project.resolve(),a.candidate_freeze.resolve())
    elif a.action=='build':build(a.output.resolve(),a.juce.resolve(),a.cmake.resolve(),a.ctest.resolve())
    elif a.action=='host':return 0 if host(a.output.resolve()) else 1
    else:print(json.dumps(check(a.output.resolve()),indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
