#!/usr/bin/env python3
"""VoxShift-specific isolated-formant campaign; generic mechanisms use DSP Lab.

See docs/FORMANT_STUDY.md. Capture fresh references or re-render a candidate
against hash-verified archived references. Audio remains in ignored measurements/.
"""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.archive import validate_capture_archive
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.waveform import compare

from candidate_host import DEFAULTS
from run import (ROOT, CANDIDATE, REFERENCE, capture_pair, fixtures,
                 listening_page, reference_controls, source_identity)

FORMANTS = '-12,-6,-3,0,3,6,12'
DEV = ('focus-v1-tone_250_-12', 'focus-v1-burst', 'voxshift-v1-vowel-glide', 'user-00')
HELDOUT = ('focus-v1-stereo', 'user-01')
POLICY = ('fresh process/instance per candidate; Pitch=0, Drive=0, Mix=100, '
          'Link=0, Mode=Transpose, Output=0, Bypass=0; no gain, polarity or '
          'per-case delay fit; 250ms preroll + 1s tail retained')


def controls(formant):
    """Return all eight controls explicitly; formant units are semitones."""
    return {**DEFAULTS, 'Formant': formant}


def case_name(formant):
    return 'formant-' + ('m' if formant < 0 else 'p') + format(abs(formant), 'g').replace('.', '_')


def read_json(path):
    return json.loads(Path(path).read_text())


def validate_reference(case, input_path, rate, block, settings, reference):
    """Require VoxShift's physical controls and timing through shared validation."""
    expected_controls=reference_controls(settings)
    return validate_capture_archive(
        case/'reference/manifest.json', input_path, case/'reference/output.wav',
        plugin_path=reference,
        expected={'sample_rate':rate, 'block_size':block, 'normalization':'none',
                  'host_latency_compensation':False, 'reset':'fresh instance, reset=False',
                  'settings':expected_controls},
        readback=expected_controls, numeric_atol=.05,
    )


def rerender(root, name, archived, input_path, source, rate, block, settings, candidate, reference):
    """Use the existing VoxShift ABI worker with a verified archived reference."""
    ref_manifest = validate_reference(archived, input_path, rate, block, settings, reference)
    directory = root/name
    directory.mkdir(parents=True, exist_ok=False)
    config = {'plugin': str(candidate), 'rate': rate, 'block': block, 'controls': settings}
    write_json(directory/'candidate-config.json', config)
    candidate_audio = render_float32([sys.executable, Path(__file__).with_name('candidate_host.py'),
        directory/'candidate-config.json', directory/'candidate-manifest.json'], source)
    wavfile.write(directory/'candidate.wav', rate, candidate_audio)
    manifest = read_json(directory/'candidate-manifest.json')
    manifest.update(input_sha256=sha256(input_path), output_sha256=sha256(directory/'candidate.wav'))
    write_json(directory/'candidate-manifest.json', manifest)
    shutil.copytree(archived/'reference', directory/'reference')
    reference = read_float32_stereo(directory/'reference/output.wav', rate)
    write_json(directory/'reference-reuse.json', {'source_case': str(archived),
        'source_manifest_sha256': sha256(archived/'reference/manifest.json'),
        'verification': 'bundle, input, output, settings/readback, rate/block, reset and timing'})
    return directory, reference, candidate_audio, ref_manifest, manifest


def run(args):
    if args.rate not in (44100,48000,96000) or args.block < 1:
        raise ValueError('Use 44100, 48000 or 96000 Hz and a positive block size')
    formants = [float(x) for x in args.formants.split(',')]
    if not formants or len(set(formants)) != len(formants) or any(not math.isfinite(f) or abs(f)>12 for f in formants):
        raise ValueError('Use distinct finite formants in [-12,12] semitones')
    probes = fixtures(args.rate,args.input)
    selected = args.probes.split(',') if args.probes else [p for p in
        (DEV if args.split=='dev' else HELDOUT if args.split=='heldout' else DEV+HELDOUT) if p in probes]
    if not selected or len(set(selected))!=len(selected) or set(selected)-set(probes):
        raise ValueError('Select existing, distinct probes; user-00/user-01 require matching --input files')
    plan = {'objective':'isolated formant reference fidelity; no sonic identity verdict',
        'formant_semitones':formants,'probes':selected,'pair_count':len(formants)*len(selected),
        'split':args.split,'rate':args.rate,'block':args.block,'policy':POLICY,
        'split_membership':{p:'heldout' if p in HELDOUT else 'development' if p in DEV else 'custom' for p in selected}}
    if args.plan:
        print(json.dumps(plan,indent=2));return plan
    candidate=args.candidate.resolve(strict=True)
    reference=args.reference.resolve(strict=True)
    hashes=bundle_hashes(reference)
    archived=args.reuse_reference.resolve(strict=True) if args.reuse_reference else None
    archive_summary=read_json(archived/'summary.json') if archived else None
    if archived and (archive_summary['rate']!=args.rate or archive_summary['block']!=args.block):
        raise ValueError('Reference run rate/block must match the requested run')
    root=args.output.resolve();root.mkdir(parents=True,exist_ok=False)
    identity=source_identity();identity['files_sha256']['comparison/formant_study.py']=sha256(__file__)
    provenance={**plan,'dsp_lab':toolchain(),'source':identity,'candidate_sha256':sha256(candidate),
        'external_candidate_source_files':{str(p.resolve(strict=True)):sha256(p) for p in args.candidate_source},
        'candidate_build_definitions':args.candidate_define,
        'reference_sha256':hashes,'created_utc':datetime.now(timezone.utc).isoformat(),
        'reference_reuse':({'run':str(archived),'summary_sha256':sha256(archived/'summary.json'),
                            'original_source':archive_summary.get('source')} if archived else None),
        'user_inputs':[{'path':str(p.resolve()),'sha256':sha256(p)} for p in args.input]}
    write_json(root/'run.json',provenance)
    rows=[]
    try:
        inputs=root/'inputs';inputs.mkdir()
        impulse=np.zeros((args.rate*2,2),dtype='float32');at=args.rate//4;impulse[at]=.25
        impulse_path=inputs/'impulse.wav';wavfile.write(impulse_path,args.rate,impulse)
        def pair(name,path,source,settings,old_case=None):
            if archived:
                return rerender(root,name,old_case,path,source,args.rate,args.block,settings,candidate,reference)
            return capture_pair(root,name,path,source,args.rate,args.block,settings,reference,candidate)
        _,ref,cand,rm,cm=pair('calibration',impulse_path,impulse,controls(0),archived/'calibration' if archived else None)
        delays={}
        for label,audio in [('reference',ref),('candidate',cand)]:
            peaks=[int(np.argmax(np.abs(audio[:,ch])))-at for ch in range(2)]
            if peaks[0]!=peaks[1] or np.max(np.abs(audio))<1e-6:raise ValueError('Invalid impulse calibration: '+label)
            delays[label]=peaks[0]
        offset=delays['candidate']-delays['reference']
        calibration={'measured_impulse_peak_delay_samples':delays,'candidate_offset_frames':offset,
            'reported_latency_samples':{'reference':rm['reported_latency_samples'],'candidate':cm['reported_latency_samples']},
            'policy':'one neutral impulse calibration fixed across all formant settings; no per-case fitting'}
        write_json(root/'calibration.json',calibration)
        for probe in selected:
            source=probes[probe];path=inputs/(probe+'.wav');wavfile.write(path,args.rate,source)
            for formant in formants:
                settings=controls(formant);name=probe+'/'+case_name(formant);old_case=None
                if archived:
                    matches=[row for row in archive_summary['rows'] if row['id'].split('/')[0]==probe and row['settings']==settings]
                    if len(matches)!=1:raise ValueError(f'Expected exactly one archived {probe}, Formant={formant}; got {len(matches)}')
                    old_case=archived/matches[0]['path']
                print(('Re-rendering ' if archived else 'Capturing ')+name,flush=True)
                directory,ref,cand,rm,cm=pair(name,path,source,settings,old_case)
                row={'id':name,'path':name,'settings':settings,'reference_settings':rm['readback'],
                    'split':plan['split_membership'][probe], 'raw':compare(ref,cand,args.rate),
                    'fixed_delay':compare(ref,cand,args.rate,offset)}
                write_json(directory/'comparison.json',row);rows.append(row)
        result={**provenance,'status':'measured','calibration':calibration,'case_count':len(rows),'rows':rows,
                'conclusion':'Measurements only; sonic identity requires independent listening evidence.'}
        write_json(root/'summary.json',result);listening_page(root,rows)
        print('Completed '+str(len(rows))+' isolated-formant comparisons: '+str(root/'summary.json'))
        return result
    except Exception as error:
        write_json(root/'failure.json',{'status':'failed','error':str(error),'completed':len(rows)});raise


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True,help='new output directory, never reused')
    ap.add_argument('--reference',type=Path,default=REFERENCE)
    ap.add_argument('--candidate',type=Path,default=CANDIDATE)
    ap.add_argument('--candidate-define',action='append',default=[],help='actual compile definition used for candidate provenance; repeat as needed')
    ap.add_argument('--candidate-source',type=Path,action='append',default=[],help='source artifact for an external candidate; repeat to record each source hash')
    ap.add_argument('--rate',type=int,default=48000)
    ap.add_argument('--block',type=int,default=128)
    ap.add_argument('--formants',default=FORMANTS,help='comma-separated semitones; use --formants=-3,0,3')
    ap.add_argument('--split',choices=('dev','heldout','all'),default='dev')
    ap.add_argument('--probes',help='explicit comma-separated profile names; overrides split selection')
    ap.add_argument('--input',type=Path,action='append',default=[],help='matching-rate stereo float32 WAVs; first dev, second heldout')
    ap.add_argument('--reuse-reference',type=Path,help='hash-verified previous comparison run; no new licensed captures')
    ap.add_argument('--plan',action='store_true',help='print selected matrix without creating files or loading plugins')
    run(ap.parse_args())


if __name__=='__main__':main()
