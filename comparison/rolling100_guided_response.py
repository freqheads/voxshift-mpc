"""Frozen guided-renderer response study using the unchanged 051/058 observer.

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
from dsp_lab.cpp import get_include
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

PIN = 'c9708385e89e8054c9dfe0c6010d3214826f5036'
CORE = '0f98563c5576017191911d2df8e0501689dd05a86ff75c09b201d55f95d62207'
GUIDED = 'f8930510c1b776ef73cfa6e2c1f47b15b9dee766832357b4d8a9a81fb9ff8dd5'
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
    for item in result:
        if not np.array_equal(item['base'][:item['event_frame']],
                              item['pair'][:item['event_frame']]):
            raise ValueError('Paired fixture prefixes differ')
    return result


def generated_probe(original):
    """Adapt only class/settings, scheduled controls and detached diagnostics."""
    text = original
    replacements = {
        '#include <LowLatencyVoiceEngine.h>': '#include <GuidedStereoRealtimeEngine.h>\n#include <memory>',
        'if(argc!=9&&argc!=10)return 2;': 'if(argc!=9&&argc!=10&&argc!=13)return 2;',
        'controls.gain=argc==10?std::strtof(argv[9],nullptr):1.f;':
            'controls.gain=argc>=10?std::strtof(argv[9],nullptr):1.f;\n'
            '    const int controlFrame=argc==13?std::atoi(argv[10]):-1;\n'
            '    const float afterPitch=argc==13?std::strtof(argv[11],nullptr):controls.pitch;\n'
            '    const float afterFormant=argc==13?std::strtof(argv[12],nullptr):controls.formant;',
        'vox::RealtimeEngine engine;': 'auto storage=std::make_unique<vox::GuidedStereoRealtimeEngine>();\n    auto& engine=*storage;',
        'settings.envelopeProfile=vox::CycleEnvelopeProfile::r4SignificantLines;':
            'settings.envelopeProfile=vox::CycleEnvelopeProfile::sourceLineNaturalCubic;\n'
            '    settings.preferStableYinOnCrossingConflict=true;',
        'const float left=input[2*i],right=input[2*i+1];':
            'if(i==controlFrame){controls.pitch=afterPitch;controls.formant=afterFormant;}\n'
            '        const float left=input[2*i],right=input[2*i+1];',
        'std::vector<ObservationRow> observations;observations.reserve(std::size_t(frames/16+2));':
            'std::vector<ObservationRow> observations;observations.reserve(std::size_t(frames/16+2));\n'
            '    using NodeRow=std::array<double,48>;std::vector<NodeRow> nodes;',
        'if(changed){observations.push_back(row);previous=row;}':
            'if(changed){observations.push_back(row);previous=row;\n'
            '            const std::array<vox::RealtimeObservation,4> values{{engine.observation(),engine.common().observation(),engine.lane(0).observation(),engine.lane(1).observation()}};\n'
            '            for(std::size_t node=0;node<values.size();++node){\n'
            '                NodeRow full{};full[0]=double(node);const auto old=observe(i,values[node]);\n'
            '                std::copy(old.begin(),old.end(),full.begin()+1);const auto& d=values[node];\n'
            '                const std::array<double,12> extra{{'+','.join('double(d.'+n+')' for n in EXTRA_FIELDS)+'}};\n'
            '                std::copy(extra.begin(),extra.end(),full.begin()+36);nodes.push_back(full);}\n'
            '        }',
        'if(!save(argv[6],stems)||!save(argv[7],observations))return 8;':
            'if(!save(argv[6],stems)||!save(argv[7],observations)||!save((std::string(argv[7])+".nodes.f64").c_str(),nodes))return 8;',
        'engine.latencySamples(),argc==10?"true":"false",':
            'engine.latencySamples(),argc>=10?"true":"false",',
    }
    for old, new in replacements.items():
        if text.count(old) != 1:
            raise ValueError('Frozen probe anchor changed: ' + old)
        text = text.replace(old, new)
    return text


def package():
    value = toolchain()
    if value.get('source_commit') != PIN or value.get('editable_install'):
        raise ValueError('Use the immutable c970 DSP Lab environment')
    return value


def prepare(args):
    package()
    source = args.source.resolve(strict=True)
    if sha256(source/'LowLatencyVoiceEngine.h') != CORE or sha256(source/'GuidedStereoRealtimeEngine.h') != GUIDED:
        raise ValueError('Unreviewed guided077 source')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source, output/'source')
    shutil.copytree(args.reference/'adapters', output/'adapters', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copyfile(args.reference/'response-policy.json', output/'historical-policy.json')
    original = args.reference/'rolling100_050_candidate_probe.cpp'
    (output/'probe.cpp').write_text(generated_probe(original.read_text()))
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
    freeze = dict(schema='voxshift-guided-response087-freeze-v1',
        status='prospective-before-compilation-projection-or-capture',
        dsp_lab=package(), parent_source=str(source),
        source_sha256=bundle_hashes(output/'source'),
        adapters_sha256=bundle_hashes(output/'adapters'),
        probe_sha256=sha256(output/'probe.cpp'),
        original_probe_sha256=sha256(original), historical_policy_sha256=sha256(output/'historical-policy.json'),
        driver_sha256=sha256(output/'driver.py'), shared_headers=bundle_hashes(get_include()),
        settings='Exact guided077 natural profile; source-origin phase, 1ms captures,350us gain,stableYIN precedence',
        recognition='Original051/058 thresholds, windows, calibration, scan cadence and confirmation endpoint unchanged; extra dynamic fixtures are exploratory, no new settling gate',
        controls='Transpose,Drive0,Mix100,Gain1,Linkoff,Bypassoff; explicit initial/after P/F in every fixture',
        no_fitting=True, no_vocals=True, no_device=True, no_cpu_timing=True,
        node_schema=['node_id', *rv.OBSERVATIONS, *EXTRA_FIELDS],
        node_ids=['aggregate','reference','left','right'],
        fixtures=[declaration(item)|dict(base_sha256=rv.digest(item['base']),
                                       pair_sha256=rv.digest(item['pair'])) for item in data])
    write_json(output/'freeze.json', freeze)
    print(output/'freeze.json')


def verify(path):
    package()
    value=json.loads(path.read_text());root=path.parent
    for field,name in (('source_sha256','source'),('adapters_sha256','adapters')):
        if bundle_hashes(root/name)!=value[field]:raise ValueError('Frozen dependency changed: '+name)
    for field,name in (('probe_sha256','probe.cpp'),('historical_policy_sha256','historical-policy.json'),('driver_sha256','driver.py')):
        if sha256(root/name)!=value[field]:raise ValueError('Frozen file changed: '+name)
    if sha256(__file__)!=value['driver_sha256'] or bundle_hashes(get_include())!=value['shared_headers']:
        raise ValueError('Running driver/shared headers differ')
    return value


def compact_scan(value, calibrated):
    rows=value['rows'];first=value['first_recognized_after_event_frames']
    post=[r for r in rows if first is not None and r['after_event_frames']>=first]
    return dict(window_frames=value['window_frames'], calibrated=calibrated,
        first_recognized_after_event_frames=first, sustained=value['sustained'],
        recognized_scan_count=sum(row['recognized'] for row in rows), scan_count=len(rows),
        all_after_first_recognized=bool(post) and all(row['recognized'] for row in post),
        last_scan_recognized=rows[-1]['recognized'])


def capture(binary,scratch,output,name,item,source,rv):
    stems_path=scratch/(name+'.stems');observations_path=scratch/(name+'.observations')
    command=[binary,item['initial_pitch'],item['initial_formant'],item['rate'],128,0,stems_path,observations_path,'-',1]
    if item['control_step'] is not None:
        step=item['control_step'];command += [step['frame'],step['pitch'],step['formant']]
    audio=render_float32(command,source)
    stems=np.fromfile(stems_path,'<f4').reshape((-1,10))
    rows=np.fromfile(observations_path,'<f8').reshape((-1,len(rv.OBSERVATIONS)))
    nodes_path=Path(str(observations_path)+'.nodes.f64')
    nodes=np.fromfile(nodes_path,'<f8').reshape((-1,48))
    if audio.shape!=source.shape or stems.shape!=(len(source),10) or not all(np.isfinite(a).all() for a in (audio,stems,rows,nodes)):
        raise ValueError('Invalid actual guided probe output')
    meta=json.loads(Path(str(stems_path)+'.json').read_text())
    meta.update(audio_sha256=rv.digest(audio),stems_sha256=sha256(stems_path),
        observations_sha256=sha256(observations_path),nodes_sha256=sha256(nodes_path),
        maximum_observations=dict(zip(rv.OBSERVATIONS,np.max(rows,axis=0).tolist())))
    traces=output/'observations';traces.mkdir(exist_ok=True)
    for source_path in (observations_path,nodes_path):shutil.copyfile(source_path,traces/source_path.name)
    return audio,stems,nodes,meta


def tracking(nodes,item,names):
    result={};event=item['event_frame'];rate=item['rate'];end=min(len(item['base']),event+round(.06*rate))
    for node,label in enumerate(('aggregate','reference','left','right')):
        rows=nodes[(nodes[:,0]==node)&(nodes[:,1]>=event)&(nodes[:,1]<=end)]
        values={name:rows[:,i+1] for i,name in enumerate(names)}
        voiced=values['voiced']>0
        if len(rows) and not np.all(values['samples']==values['frame']+1):raise ValueError('Node frame clock differs')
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


def run(args):
    freeze=verify(args.freeze);root=args.freeze.parent;output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    observer,rv=reference(root/'adapters');policy=json.loads((root/'historical-policy.json').read_text())
    data=fixture_data(observer,policy)
    actual=[declaration(i)|dict(base_sha256=rv.digest(i['base']),pair_sha256=rv.digest(i['pair'])) for i in data]
    if actual!=freeze['fixtures']:raise ValueError('Frozen fixture bytes/declarations changed')
    report=dict(schema='voxshift-guided-response087-v1',status='calibrating',freeze_sha256=sha256(args.freeze),
        dsp_lab=package(),calibration=[],cases=[],no_fitting=True,production_qualified=False)
    write_json(output/'summary.json',report)
    calibrations={}
    for item in data:
        if item['analysis']=='tracking-only-no-projection':continue
        key=(item['source_hz'],item['tag_harmonic'],item['pitch_st'],item['event_frame'])
        if key not in calibrations:
            calibrations[key]=observer.calibration(item,policy)
            report['calibration'].append(dict(key=list(key),windows=calibrations[key]))
            write_json(output/'summary.json',report)
    flags=['-std=c++17','-O2','-fvisibility=hidden','-fvisibility-inlines-hidden','-ffunction-sections','-fdata-sections']
    if sys.platform=='darwin':
        sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip());flags += ['-isystem',str(sdk/'usr/include/c++/v1')]
    binary=output/'guided_response_probe';argv=[os.environ.get('CXX','c++'),*flags,'-I'+str(root/'source'),'-I'+str(get_include()),str(root/'probe.cpp'),'-o',str(binary)]
    built=subprocess.run(argv,capture_output=True,text=True,timeout=120)
    report['build']=dict(argv=argv,returncode=built.returncode,stdout=built.stdout,stderr=built.stderr)
    write_json(output/'summary.json',report)
    if built.returncode:raise RuntimeError('Guided response compilation failed')
    report['build']['binary_sha256']=sha256(binary);report['status']='capturing'
    with audio_workspace() as temporary:
        scratch=Path(temporary)
        for item in data:
            a,astems,anodes,ameta=capture(binary,scratch,output,item['id']+'-base',item,item['base'],rv)
            b,bstems,bnodes,bmeta=capture(binary,scratch,output,item['id']+'-pair',item,item['pair'],rv)
            delta=b.astype(float)-a.astype(float);stem_delta=bstems.astype(float)-astems.astype(float);event=item['event_frame'];channel=item['channel']
            row=dict(case=declaration(item),captures=dict(base=ameta,pair=bmeta),
                prefix_output_exact=bool(np.array_equal(a[:event],b[:event])),
                output_peak=float(np.max(np.abs(b))),raw_difference=rv.timing(delta,event),
                first_nonzero_delta_after_event_frames=int(np.flatnonzero(np.max(np.abs(delta[event:]),axis=1)>0)[0]) if np.any(delta[event:]!=0) else None,
                paired_node_tracking=tracking(bnodes,item,[*rv.OBSERVATIONS,*EXTRA_FIELDS]),
                projections={},raw_curves_local=None)
            if item['analysis']!='tracking-only-no-projection':
                key=(item['source_hz'],item['tag_harmonic'],item['pitch_st'],event);cal=calibrations[key]
                curves={}
                for name,signal in (('output',delta[:,channel]),('periodic',stem_delta[:,channel]),('innovation',stem_delta[:,channel+2])):
                    curves[name]=[observer.scan(signal,item,width,policy) for width in policy['observer']['windows_frames']]
                    row['projections'][name]=[compact_scan(v,c['passed']) for v,c in zip(curves[name],cal)]
                curves_path=output/(item['id']+'-curves.json');write_json(curves_path,curves);row['raw_curves_local']=str(curves_path)
            report['cases'].append(row);write_json(output/'summary.json',report)
    verify(args.freeze);report.update(status='complete-diagnostic-only',source_unchanged=True,audio_retained=False)
    write_json(output/'summary.json',report)
    print(output/'summary.json')


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prepare');p.add_argument('--source',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.set_defaults(func=prepare)
    p=sub.add_parser('run');p.add_argument('--freeze',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.set_defaults(func=run)
    args=parser.parse_args();args.func(args)


if __name__=='__main__':main()
