"""SOURCE-ONLY pending blocked34 common-renderer response qualification port.

This adapter owns VoxShift fixture composition and acceptance declarations.
DSP Lab supplies signals, float transport, projections, scratch and provenance;
the archived response adapter supplies the original calibrated recognizer.
No benchmark clocks, private audio, device transport or output fitting is used.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

PIN = 'f3918c06f135b2a4a621f492a584627b6115c55f'
HOME34 = Path('/private/tmp/voxshift-blocked34-response-qualification')
BINDING = HOME34/'source-binding34.pending.json'
DEPENDENCIES = ('rolling100_feature_response.py', 'realtime_validation.py',
                'parameter100_features.py', 'parameter100_pitch_family.py')
EXTRA_FIELDS = ('pitchEvidenceAgeSamples', 'pitchEvidenceOldestAgeSamples',
                'pitchEvidenceNewestAgeSamples', 'pitchProvisional',
                'pitchConfirmedAvailable', 'pitchCrossingYinConflict',
                'pitchConflictOverrides', 'analysisReferenceSwitches',
                'sourceSupportOldestAgeSamples', 'sourceSupportNewestAgeSamples',
                'phaseTableSize', 'pitchConfirmedDespiteCrossingConflict')


def reference(folder):
    """Load only the frozen historical plugin adapters, never live siblings."""
    sys.path.insert(0, str(folder))
    for name in DEPENDENCIES:
        short = Path(name).stem
        if short in sys.modules:
            raise ValueError('Response dependency already imported: ' + short)
    spec = importlib.util.spec_from_file_location('rolling100_feature_response',
                                                folder / DEPENDENCIES[0])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    for name in DEPENDENCIES:
        value = sys.modules[Path(name).stem]
        if Path(value.__file__).resolve() != (folder / name).resolve():
            raise ValueError('Response dependency outside freeze: ' + name)
    return module, sys.modules['realtime_validation']


def declaration(item):
    return {k: v for k, v in item.items() if k not in ('base', 'pair')}


def fixture_data(observer, policy):
    """Retain the original 15-case prefix; append declared diagnostic witnesses."""
    result = observer.fixtures(policy)
    for index, item in enumerate(result):
        item.update(id=f'historical-{index:02d}', cohort='historical058',
                    rate=48000, channel=0, initial_pitch=item['pitch_st'],
                    initial_formant=item['formant_st'], control_step=None,
                    analysis='original058-recognizer')
    t = time_axis(48000, 48000)

    def add(name, source, f0, h, pitch, formant, event, cohort,
            channel=None, controls=None):
        base = source.copy()
        base[43200:] = 0
        tag = tone(t + 1/(4*h*f0), h*f0, .01)
        extra = np.zeros_like(base, dtype=np.float64)
        if channel is None:
            extra[event:event+7200] = stereo(tag)[event:event+7200]
        else:
            extra[event:event+7200, channel] = tag[event:event+7200]
        pair = (base.astype(np.float64) + extra).astype(np.float32)
        result.append(dict(id=name, cohort=cohort, source_hz=f0,
            tag_harmonic=h, pitch_st=pitch, formant_st=formant,
            event_frame=event, rate=48000, channel=0 if channel is None else channel,
            initial_pitch=pitch if controls is None else 0,
            initial_formant=formant if controls is None else 0,
            control_step=controls, analysis='original058-recognizer-exploratory',
            base=base, pair=pair))

    sources = {f0: observer.harmonic(f0, frames=48000)[0]
               for f0 in (110, 220, 800)}
    for f0, h in ((110, 9), (220, 5), (800, 3)):
        cold = sources[f0].copy()
        cold[:4800] = 0
        for pitch in (-12, 12):
            add(f'cold-{f0}-{pitch:+d}', cold, f0, h, pitch, pitch, 4800,
                'cold-paired-onset')
        am = (sources[f0].astype(float) *
              (0.65 + 0.35*np.sin(2*np.pi*5*t))[:, None]).astype(np.float32)
        add(f'am-{f0}', am, f0, h, 12, 12, 24000, 'warm-am-tag')
    for old, new, h in ((110, 220, 5), (220, 110, 9)):
        notes = sources[old].copy()
        notes[24000:] = sources[new][24000:]
        add(f'note-{old}-{new}', notes, new, h, 12, 12, 24000,
            'changing-note-tag')
    for pitch, formant in ((-12, -12), (-12, 12), (12, -12), (12, 12)):
        add(f'control-{pitch:+d}-{formant:+d}', sources[110], 110, 9,
            pitch, formant, 24000, 'control-step-tag',
            controls=dict(frame=24000, pitch=pitch, formant=formant))
    independent = np.column_stack((sources[110][:, 0],
                                    .7*sources[220][:, 1])).astype(np.float32)
    for channel, f0, h in ((0, 110, 9), (1, 220, 5)):
        for pitch in (-12, 12):
            add(f'independent-{channel}-{pitch:+d}', independent, f0, h,
                pitch, pitch, 24000, 'independent-stereo-tag', channel=channel)
    for rate in (44100, 96000):
        frames = rate
        axis = time_axis(rate, frames)
        channels = []
        for f0 in (110, 220):
            h = np.arange(1, int(.45*rate//f0)+1)
            amplitudes = sys.modules['parameter100_features'].envelope(h*f0)
            gain = 10**(-18/20)/np.sqrt(.5*np.sum(amplitudes**2))
            body = sum(tone(axis+1/(4*k*f0), k*f0, a)
                       for k, a in zip(h, amplitudes))*gain
            channels.append(body)
        event = rate//2
        body = channels[0].copy()
        body[event:] = channels[1][event:]
        base = stereo(body).astype(np.float32)
        base[int(.9*rate):] = 0
        result.append(dict(id=f'rate-note-{rate}', cohort='cross-rate-tracking-only',
            source_hz=220, tag_harmonic=None, pitch_st=12, formant_st=12,
            event_frame=event, rate=rate, channel=0, initial_pitch=12,
            initial_formant=12, control_step=None, analysis='tracking-only-no-projection',
            base=base, pair=base.copy()))
    # Additional mode/control witnesses retain the observer's exact .5/2 ratio
    # on known C4 input. Off-target mode correction uses native80's pitch gates.
    c4=440.*2**((60.-69.)/12.)
    source=observer.harmonic(c4,frames=48000)[0]
    for mode in (1,2):
        for pitch in (-12,12):
            for changing in (False,True):
                add(f'mode{mode}-{pitch:+d}-step{int(changing)}',source,c4,5,
                    pitch,pitch,24000,'mode-step-tag' if changing else 'mode-tag',
                    controls=dict(frame=24000,pitch=pitch,formant=pitch) if changing else None)
                result[-1].update(initial_mode=0 if changing else mode,after_mode=mode)
    # Reset at the paired event in both paths; retain full pre/post-reset output.
    for pitch in (-12,12):
        add(f'reset220-{pitch:+d}',sources[220],220,5,pitch,pitch,24000,'reset-tag')
        result[-1]['reset_frame']=24000
    for item in result:
        item.setdefault('initial_mode',0);item.setdefault('after_mode',item['initial_mode'])
        item.setdefault('reset_frame',-1)
        if not np.array_equal(item['base'][:item['event_frame']],
                              item['pair'][:item['event_frame']]):
            raise ValueError('Paired fixture prefixes differ')
    return result


def package():
    value = toolchain()
    expected={'package':'freqheads-dsp-lab','version':'1.2.0.dev32','source_commit':PIN}
    environment=Path('/private/tmp/voxshift-blocked34-successor-env')
    if (value!=expected or Path(sys.prefix).resolve()!=environment.resolve()
            or not Path(get_include()).resolve().is_relative_to(environment)):
        raise ValueError('Use the exact immutable published runtime32 successor environment')
    return value


def binding():
    value=json.loads(BINDING.read_text())
    required={'build34','runtime32_binding','runtime32_direct_url',
        'native80_admission34','native80_process34','native80_summary34',
        'native80_manifest34','native80_execution34','native80_independent34',
        'native_member34','native_member_check34','arm_member34','arm_member_check34',
        'historical_sdk32_proof34','completed087_handoff','completed087_verification',
        'frozen087_probe','frozen087_driver','frozen087_freeze','frozen087_policy',
        'observer48','observer_realtime','observer_features','observer_family',
        'routing_probe','allocation_probe','compiler_wrapper','adapter34','probe34','observer441'}
    if (value.get('schema')!='voxshift-common-blocked34-response-source-binding-v1'
            or value.get('status')!='root_reviewed_ready_for_explicit_execution'
            or not required<=set(value.get('files',{}))):
        raise ValueError('Pending source-only response binding is not executable')
    for row in value['files'].values():
        if sha256(row['path'])!=row['sha256']:raise ValueError('Reviewed response input changed')
    if os.environ.get('CXX')!=value['files']['compiler_wrapper']['path'] or os.environ.get('CXXFLAGS','')!='':
        raise ValueError('Use the exact reviewed production wrapper with empty CXXFLAGS')
    build=json.loads(Path(value['files']['build34']['path']).read_text())
    runtime=json.loads(Path(value['files']['runtime32_binding']['path']).read_text())
    direct=json.loads(Path(value['files']['runtime32_direct_url']['path']).read_text())
    candidate=build['candidate34'];definitions=candidate['definitions']
    if (build.get('schema')!='voxshift-blocked34-sdk-build-v1'
            or build['after']['package']!=package() or runtime['package']!=package()
            or build.get('status')!='built_candidate_only_no_audio_no_timing'
            or build.get('bindings_unchanged') is not True or build['before']!=build['after']
            or build['after']['runtime_binding']!=value['files']['runtime32_binding']
            or direct.get('vcs_info',{}).get('commit_id')!=PIN or direct.get('dir_info',{}).get('editable')
            or len(definitions)!=28 or definitions!=dict(build['baseline32']['project']['definitions'],
                VOXSHIFT_RESEARCH_PITCH_BACKEND=6)
            or definitions.get('VOXSHIFT_RESEARCH_PITCH_BACKEND')!=6
            or definitions.get('VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT')!=1
            or definitions.get('VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP')!=1
            or definitions.get('VOXSHIFT_STUDIO_RENDERER')!=0
            or definitions.get('VOXSHIFT_GUIDED_STEREO_RENDERER')!=0
            or definitions.get('VOXSHIFT_RESEARCH_CROSSING_VERIFICATION_SCRATCH',0)!=0):
        raise ValueError('Actual full28 selector6/startup1/snapshot1 SDK34/runtime32 role required')
    source=Path(candidate['path'])/'src'
    if {p.name:sha256(p) for p in source.iterdir() if p.is_file()}!=candidate['source14']:
        raise ValueError('Actual SDK34 source14 changed')
    headers={p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}
    if headers!=build['after']['headers60'] or headers!=runtime['headers60'] or len(headers)!=60:
        raise ValueError('Exact installed published runtime32 header closure required')
    if Path(get_include()).resolve()!=Path(runtime['include']).resolve():
        raise ValueError('Actual SDK34 include environment differs')
    for dependencies in candidate['compiled_dependencies'].values():
        if any(sha256(path)!=expected for path,expected in dependencies.items()):
            raise ValueError('Actual compiled SDK34 dependency changed')
    for relative,expected in candidate['binaries'].items():
        if sha256(Path(candidate['path'])/relative)!=expected:raise ValueError('Actual SDK34 library changed')
    records={name:json.loads(Path(value['files'][name]['path']).read_text()) for name in (
        'native80_admission34','native80_process34','native80_summary34','native80_manifest34',
        'native80_execution34','native80_independent34','native_member34','native_member_check34',
        'arm_member34','arm_member_check34','completed087_verification')}
    admission=records['native80_admission34'];parent=records['native80_process34']
    manifest=records['native80_manifest34'];execution=records['native80_execution34']
    if (admission.get('target')!='native' or admission.get('full80_quality_pitch_bridge_gate_pass') is not True
            or admission.get('complete_ARM_callback_gate_pass') is not False
            or admission['source_process']!=value['files']['native80_process34']
            or admission['summary']!=value['files']['native80_summary34']
            or admission['native_member_witness']!=value['files']['native_member34']
            or admission['compiled_runtimes']['candidate']!=package()
            or parent.get('returncode')!=0 or parent.get('argv')!=parent.get('actual_completed_process_args')
            or parent.get('finalized_after_run_case_cleanup') is not True
            or parent['artifact']!=value['files']['native80_summary34']
            or execution['execution_manifest']!=value['files']['native80_manifest34']
            or execution['sdk_build34']!=value['files']['build34']
            or manifest['historical_sdk32_dependency_proof']!=value['files']['historical_sdk32_proof34']):
        raise ValueError('Actual completed retained-native80 signal/member/SDK34 prerequisite closure required')
    independent=records['native80_independent34']
    if (independent.get('passed') is not True or independent.get('failures')!=[]
            or independent['native_admission']!=value['files']['native80_admission34']
            or independent['source_process']!=value['files']['native80_process34']
            or independent['summary']!=value['files']['native80_summary34']
            or independent['historical_dependency_proof']!=value['files']['historical_sdk32_proof34']
            or independent['source14']!=candidate['source14'] or independent['candidate_runtime']!=package()):
        raise ValueError('Passed independent native80 audit bound to actual SDK34 required')
    for target in ('native','arm'):
        member=records[target+'_member34'];check=records[target+'_member_check34']
        if (member.get('pass') is not True or member.get('cleanup_passed') is not True
                or member.get('finalized_after_cleanup') is not True or check.get('pass') is not True
                or check['summary']!=value['files'][target+'_member34']):
            raise ValueError('Actual completed '+target+' member witness/check required')
    historical=records['completed087_verification']
    if historical.get('passed') is not True or (historical['calibration_qualified'],historical['calibration_total'])!=(88,95):
        raise ValueError('Exact completed087 diagnostic lineage required; never a current34 response pass')
    return value,build


def prepare(args):
    package();bound,build=binding()
    source = args.source.resolve(strict=True)
    if source!=(Path(build['candidate34']['path'])/'src').resolve():
        raise ValueError('Use the actual frozen SDK34 candidate source14')
    if args.reference.resolve()!=Path(bound['reference087']).resolve():
        raise ValueError('Use the reviewed frozen087 observer source closure')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source, output/'source')
    shutil.copytree(args.reference/'adapters', output/'adapters', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copyfile(args.reference/'historical-policy.json', output/'historical-policy.json')
    original = args.reference/'probe.cpp'
    shutil.copyfile(HOME34/'common_response34.cpp',output/'probe.cpp')
    shutil.copyfile(HOME34/'response441_v1.py',output/'response441_v1.py')
    functional=output/'functional';functional.mkdir()
    for name in ('rolling110_gate_probe.cpp','realtime_lifecycle_probe.cpp'):
        shutil.copyfile(Path(bound['consumer'])/'tests'/name,functional/name)
    shutil.copyfile(__file__, output/'driver.py')
    observer, rv = reference(output/'adapters')
    policy = json.loads((output/'historical-policy.json').read_text())
    data = fixture_data(observer, policy)
    historical = json.loads((args.reference/'freeze.json').read_text())
    for item, old in zip(data[:15], historical['fixtures']):
        if (rv.digest(item['base']) != old['base_sha256']
                or rv.digest(item['pair']) != old['pair_sha256']
                or item['event_frame'] != old['event_frame']):
            raise ValueError('Historical058 fixture prefix differs')
    rate441=load441(output/'response441_v1.py')
    target=rate441.fixtures(data,sys.modules['parameter100_features'].envelope)
    freeze = dict(schema='voxshift-common-blocked34-response-freeze-v1',
        status='prospective-before-compilation-projection-or-capture',
        dsp_lab=package(), parent_source=str(source),
        source_sha256=bundle_hashes(output/'source'),
        adapters_sha256=bundle_hashes(output/'adapters'),
        probe_sha256=sha256(output/'probe.cpp'),
        original_probe_sha256=sha256(original), historical_policy_sha256=sha256(output/'historical-policy.json'),
        source_binding={'path':str(BINDING),'sha256':sha256(BINDING)},
        actual_sdk_build=bound['files']['build34'],definitions=build['candidate34']['definitions'],
        bound_inputs=bound['files'],
        rate441_adapter_sha256=sha256(output/'response441_v1.py'),rate441_policy=rate441.POLICY,
        functional_sha256=bundle_hashes(functional),
        driver_sha256=sha256(output/'driver.py'), shared_headers=bundle_hashes(get_include()),
        settings='Actual full28 common SelectedEngine and canonical rollingSettings, including confirmed110 route',
        recognition='Frozen051/058-48k observer unchanged; native44100 uses explicit response441-v1 with independent calibration and declared time conversion; no new settling gate',
        controls='Drive0,Mix100,Gain1,Linkoff,Bypassoff; explicit initial/after Pitch/Formant/mode and reset frame; original cases Transpose, declared mode witnesses Quantize/Robot',
        no_fitting=True, no_vocals=True, no_device=True, no_cpu_timing=True,
        node_schema=['node_id', *rv.OBSERVATIONS, *EXTRA_FIELDS],
        node_ids=['common'],
        fixtures=[declaration(item)|dict(base_sha256=rv.digest(item['base']),
                                       pair_sha256=rv.digest(item['pair'])) for item in data],
        target441_fixtures=[declaration(item)|dict(base_sha256=rv.digest(item['base']),
                                       pair_sha256=rv.digest(item['pair'])) for item in target])
    write_json(output/'freeze.json', freeze)
    print(output/'freeze.json')


def verify(path):
    package();bound,build=binding()
    value=json.loads(path.read_text());root=path.parent
    if (value['definitions']!=build['candidate34']['definitions']
            or value['actual_sdk_build']!=bound['files']['build34']
            or {p.name:sha256(p) for p in (root/'source').iterdir() if p.is_file()}!=build['candidate34']['source14']
            or sha256(root/'probe.cpp')!=bound['files']['probe34']['sha256']
            or sha256(root/'response441_v1.py')!=bound['files']['observer441']['sha256']
            or sha256(root/'historical-policy.json')!=bound['files']['frozen087_policy']['sha256']
            or sha256(root/'functional/rolling110_gate_probe.cpp')!=bound['files']['routing_probe']['sha256']
            or sha256(root/'functional/realtime_lifecycle_probe.cpp')!=bound['files']['allocation_probe']['sha256']):
        raise ValueError('Actual full28 source34 or independently bound observer policy differs')
    for key in ('observer48','observer_realtime','observer_features','observer_family'):
        row=bound['files'][key]
        if sha256(root/'adapters'/Path(row['path']).name)!=row['sha256']:
            raise ValueError('Frozen original48k observer closure changed')
    for field,name in (('source_sha256','source'),('adapters_sha256','adapters')):
        if bundle_hashes(root/name)!=value[field]:raise ValueError('Frozen dependency changed: '+name)
    for field,name in (('probe_sha256','probe.cpp'),('historical_policy_sha256','historical-policy.json'),('driver_sha256','driver.py')):
        if sha256(root/name)!=value[field]:raise ValueError('Frozen file changed: '+name)
    if sha256(__file__)!=value['driver_sha256'] or bundle_hashes(get_include())!=value['shared_headers']:
        raise ValueError('Running driver/shared headers differ')
    if (value['source_binding']!={'path':str(BINDING),'sha256':sha256(BINDING)}
            or sha256(root/'response441_v1.py')!=value['rate441_adapter_sha256']
            or bundle_hashes(root/'functional')!=value['functional_sha256']):
        raise ValueError('Blocked34 observer/routing/source binding changed')
    return value


def load441(path):
    spec=importlib.util.spec_from_file_location('voxshift_response441_v1',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def compact_scan(value, calibrated):
    rows=value['rows'];first=value['first_recognized_after_event_frames']
    post=[r for r in rows if first is not None and r['after_event_frames']>=first]
    return dict(window_frames=value['window_frames'], calibrated=calibrated,
        qualified_sustained_tag_recognized=bool(value['sustained']) if calibrated else None,
        interpretation='calibrated-tag-observation' if calibrated else 'unqualified-window-no-candidate-verdict',
        first_recognized_after_event_frames=first, sustained=value['sustained'],
        recognized_scan_count=sum(row['recognized'] for row in rows), scan_count=len(rows),
        all_after_first_recognized=bool(post) and all(row['recognized'] for row in post),
        last_scan_recognized=rows[-1]['recognized'])


def capture(binary,scratch,output,name,item,source,rv):
    stems_path=scratch/(name+'.stems');observations_path=scratch/(name+'.observations')
    command=[binary,item['initial_pitch'],item['initial_formant'],item['rate'],item.get('block',128),0,stems_path,observations_path,'-',1]
    step=item['control_step'] or dict(frame=-1,pitch=item['initial_pitch'],formant=item['initial_formant'])
    command += [step['frame'],step['pitch'],step['formant'],item['initial_mode'],item['after_mode'],item['reset_frame']]
    audio=render_float32(command,source)
    stems=np.fromfile(stems_path,'<f4').reshape((-1,10))
    rows=np.fromfile(observations_path,'<f8').reshape((-1,len(rv.OBSERVATIONS)))
    nodes_path=Path(str(observations_path)+'.nodes.f64')
    nodes=np.fromfile(nodes_path,'<f8').reshape((-1,48))
    if audio.shape!=source.shape or stems.shape!=(len(source),10) or not all(np.isfinite(a).all() for a in (audio,stems,rows,nodes)):
        raise ValueError('Invalid actual common34 probe output')
    meta=json.loads(Path(str(stems_path)+'.json').read_text())
    if (meta.get('snapshot_flag')!=1 or meta.get('round_to_nearest_preserved') is not True
            or meta.get('fp_control_before')!=meta.get('fp_control_after')
            or meta.get('latency_samples')!=0):raise ValueError('Common34 source/FP/queue contract failed')
    meta.update(audio_sha256=rv.digest(audio),stems_sha256=sha256(stems_path),
        observations_sha256=sha256(observations_path),nodes_sha256=sha256(nodes_path),
        maximum_observations=dict(zip(rv.OBSERVATIONS,np.max(rows,axis=0).tolist())))
    receipts=output/'captures';receipts.mkdir(exist_ok=True)
    write_json(receipts/(name+'.json'),meta)
    if any(meta['maximum_observations'][name]!=0 for name in
            ('modelFailures','futureReadAttempts','staleReadAttempts','filterFailures')):
        raise ValueError('Original ordinary model/history/filter zero-failure contract failed')
    traces=output/'observations';traces.mkdir(exist_ok=True)
    for source_path in (observations_path,nodes_path):shutil.copyfile(source_path,traces/source_path.name)
    return audio,stems,nodes,meta


def tracking(nodes,item,names):
    result={};event=item['event_frame'];rate=item['rate'];end=min(len(item['base']),event+round(.06*rate))
    for node,label in enumerate(('common',)):
        rows=nodes[(nodes[:,0]==node)&(nodes[:,1]>=event)&(nodes[:,1]<=end)]
        values={name:rows[:,i+1] for i,name in enumerate(names)}
        voiced=values['voiced']>0
        reset=item.get('reset_frame',-1)
        clocks=values['frame']+1-(np.where(values['frame']>=reset,reset,0) if reset>=0 else 0)
        if len(rows) and not np.all(values['samples']==clocks):raise ValueError('Node/reset frame clock differs')
        expected=item['source_hz']
        if item['cohort']=='independent-stereo-tag':
            expected=(110 if label=='left' else 220) if label in ('left','right') else None
        valid=voiced&(values['sourceHz']>0)
        errors=1200*np.log2(values['sourceHz'][valid]/expected) if expected else np.minimum(
            np.abs(1200*np.log2(values['sourceHz'][valid]/110)),
            np.abs(1200*np.log2(values['sourceHz'][valid]/220)))
        good=valid.copy();good[valid]=np.abs(errors)<=25
        first=np.flatnonzero(good)
        result[label]=dict(sampled_rows=len(rows), voiced_rows=int(np.count_nonzero(voiced)),
            expected_source_hz=expected, reference_allowed_sources_hz=[110,220] if expected is None else None,
            first_sampled_voiced_within25c_after_event_frames=int(values['frame'][first[0]]-event) if len(first) else None,
            maximum_abs_source_error_cents=float(np.max(np.abs(errors))) if len(errors) else None,
            sampled_voiced_outside25c=int(np.count_nonzero(np.abs(errors)>25)),
            first_sampled_model_after_event_frames=int(values['frame'][np.flatnonzero(values['modelValid']>0)[0]]-event) if np.any(values['modelValid']>0) else None,
            counters_max={name:float(np.max(values[name])) if len(rows) else None for name in ('modelFailures','futureReadAttempts','staleReadAttempts','filterFailures')})
    return result


def compile_flags(freeze,contraction):
    flags=['-std=c++17','-O2','-fvisibility=hidden','-fvisibility-inlines-hidden','-ffunction-sections','-fdata-sections']
    flags += ['-D'+key+'='+str(value) for key,value in freeze['definitions'].items()]
    if contraction=='off':flags+=['-ffp-contract=off']
    return flags


def routing(args):
    """Run the unchanged maintained110 probe on source34, grouping1 versus128.

    Its auxiliary direct guided-engine witnesses remain test instruments; they
    do not make the selected full28 common product an independent-note renderer.
    """
    freeze=verify(args.freeze);root=args.freeze.parent
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    flags=compile_flags(freeze,args.contraction)+['-DVOXSHIFT_REALTIME_TEST_ACCESS=1']
    report=dict(schema='voxshift-common34-routing-v1',passed=False,status='before-builds',
        freeze_sha256=sha256(args.freeze),contraction=args.contraction,
        actual_definitions=freeze['definitions'],flags=flags,
        limits='Unchanged common110 routing/reset/controls/allocation and1/128 tick grouping at44100/48000; not installed-host callbacks or transformed recognition.')
    write_json(output/'summary.json',report)
    try:
        result=compare_programs(root/'functional/rolling110_gate_probe.cpp',
            [root/'source',get_include()],[root/'source',get_include()],
            compiler=os.environ.get('CXX','c++'),flags=flags+['-DVOXSHIFT_TEST_BLOCK=1'],
            candidate_flags=flags+['-DVOXSHIFT_TEST_BLOCK=128'],timeout=240)
        parsed=[json.loads(row['stderr'].splitlines()[-1]) for row in result['variants']]
        passed=result['equal'] and all(row['passed'] for row in parsed)
        verify(args.freeze)
        report.update(passed=passed,status='passed' if passed else 'failed-retained',
                      comparison=result,functional=parsed)
    except BaseException as error:
        report.update(status='failed-retained',error_type=type(error).__name__,error=str(error))
        if isinstance(error,subprocess.CalledProcessError):
            report['stderr']=error.stderr.decode(errors='replace') if isinstance(error.stderr,bytes) else error.stderr
        raise
    finally:write_json(output/'summary.json',report)
    return 0 if report['passed'] else 1


def run(args):
    freeze=verify(args.freeze);root=args.freeze.parent;output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    observer,rv=reference(root/'adapters');policy=json.loads((root/'historical-policy.json').read_text())
    data=fixture_data(observer,policy);target=load441(root/'response441_v1.py')
    native441=target.fixtures(data,sys.modules['parameter100_features'].envelope)
    for items,key in ((data,'fixtures'),(native441,'target441_fixtures')):
        actual=[declaration(i)|dict(base_sha256=rv.digest(i['base']),pair_sha256=rv.digest(i['pair'])) for i in items]
        if actual!=freeze[key]:raise ValueError('Frozen fixture bytes/declarations changed')
    report=dict(schema='voxshift-common-blocked34-response-v1',status='calibrating',
        freeze_sha256=sha256(args.freeze),dsp_lab=package(),contraction=args.contraction,
        actual_definitions=freeze['definitions'],calibration=[],cases=[],no_fitting=True,
        production_qualified=False,unvoiced_scope_decision='separate_pending',audio_retained=False)
    write_json(output/'summary.json',report);scratch=None
    try:
        calibrations={}
        # Finish and retain ALL48k/44100 controls before compilation/candidate output.
        for item in data+native441:
            if item['analysis']=='tracking-only-no-projection':continue
            method=target if item['rate']==44100 else observer
            key=(item['rate'],item['source_hz'],item['tag_harmonic'],item['pitch_st'],item['event_frame'])
            if key not in calibrations:
                calibrations[key]=method.calibration(item,policy)
                report['calibration'].append(dict(key=list(key),windows=calibrations[key],
                    version='response441-v1' if item['rate']==44100 else 'unchanged-frozen051-058-48k'))
                write_json(output/'summary.json',report)
        with audio_workspace() as temporary:
            scratch=Path(temporary);binary=scratch/'common34_response_probe'
            argv=[os.environ.get('CXX','c++'),*compile_flags(freeze,args.contraction),
                '-I'+str(root/'source'),'-I'+str(get_include()),str(root/'probe.cpp'),'-o',str(binary)]
            built=subprocess.run(argv,capture_output=True,text=True,timeout=120)
            report['build']=dict(argv=argv,returncode=built.returncode,stdout=built.stdout,stderr=built.stderr)
            write_json(output/'summary.json',report)
            if built.returncode:raise RuntimeError('Actual common34 response compilation failed')
            report['build']['binary_sha256']=sha256(binary);report['status']='capturing'
            for item in data+native441:
                report['active_case']=declaration(item);write_json(output/'summary.json',report)
                a,astems,anodes,ameta=capture(binary,scratch,output,item['id']+'-base',item,item['base'],rv)
                b,bstems,bnodes,bmeta=capture(binary,scratch,output,item['id']+'-pair',item,item['pair'],rv)
                delta=b.astype(float)-a.astype(float);stem_delta=bstems.astype(float)-astems.astype(float)
                event=item['event_frame'];channel=item['channel'];rate=item['rate']
                first=int(np.flatnonzero(np.max(np.abs(delta[event:]),axis=1)>0)[0]) if np.any(delta[event:]!=0) else None
                row=dict(case=declaration(item),captures=dict(base=ameta,pair=bmeta),
                    prefix_output_exact=bool(np.array_equal(a[:event],b[:event])),
                    output_peak=float(np.max(np.abs(b))),raw_difference=rv.timing(delta,event),
                    first_nonzero_delta_after_event_frames=first,
                    first_nonzero_delta_after_event_ms=first*1000/rate if first is not None else None,
                    full_final2048_tail_peak=float(np.max(np.abs(b[-2048:]))),
                    paired_node_tracking=tracking(bnodes,item,[*rv.OBSERVATIONS,*EXTRA_FIELDS]),
                    projections={},raw_curves_local=None,exact_replays=[])
                report['cases'].append(row);write_json(output/'summary.json',report)
                if not row['prefix_output_exact']:raise ValueError('Paired-prefix causality failed')
                for block in (128,1,37,511):
                    replay,stems,nodes,meta=capture(binary,scratch,output,item['id']+'-replay'+str(block),
                        dict(item,block=block),item['pair'],rv)
                    exact=replay.tobytes()==b.tobytes() and stems.tobytes()==bstems.tobytes() and nodes.tobytes()==bnodes.tobytes()
                    row['exact_replays'].append(dict(block=block,exact=exact,metadata=meta))
                    if not exact:raise ValueError('Own reset/replay or tick partition changed complete output/stems/nodes')
                if item['analysis']!='tracking-only-no-projection':
                    method=target if rate==44100 else observer
                    current_policy=target.POLICY if rate==44100 else policy
                    key=(rate,item['source_hz'],item['tag_harmonic'],item['pitch_st'],event);cal=calibrations[key]
                    curves={}
                    for name,signal in (('output',delta[:,channel]),('periodic',stem_delta[:,channel]),('innovation',stem_delta[:,channel+2])):
                        curves[name]=[method.scan(signal,item,width,current_policy) for width in current_policy['observer']['windows_frames']]
                        row['projections'][name]=[compact_scan(v,c['passed']) for v,c in zip(curves[name],cal)]
                    curves_path=output/(item['id']+'-curves.json');write_json(curves_path,curves);row['raw_curves_local']=str(curves_path)
                write_json(output/'summary.json',report)
        verify(args.freeze);report.update(status='complete-diagnostic-only-no-production-admission',source_unchanged=True)
    except BaseException as error:
        report.update(status='failed-retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        report['scratch_removed']=scratch is None or not scratch.exists()
        report['audio_retained']=not report['scratch_removed']
        if not report['scratch_removed']:report['status']='failed-retained-cleanup-incomplete'
        write_json(output/'summary.json',report)
    print(output/'summary.json');return 0 if report['scratch_removed'] else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prepare');p.add_argument('--source',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.set_defaults(func=prepare)
    p=sub.add_parser('run');p.add_argument('--freeze',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.set_defaults(func=run)
    p.add_argument('--contraction',choices=('production','off'),required=True)
    p=sub.add_parser('routing');p.add_argument('--freeze',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--contraction',choices=('production','off'),required=True);p.set_defaults(func=routing)
    args=parser.parse_args();return args.func(args)


if __name__=='__main__':raise SystemExit(main())
