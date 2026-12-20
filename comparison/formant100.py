#!/usr/bin/env python3
"""Evaluate one predeclared VoxShift F100 candidate against archived references."""
import argparse
import contextlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace

import numpy as np
from dsp_lab.campaign import completed_cases
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
import formant_study as study
from run import ROOT, REFERENCE, SUFFIX

BASELINE = Path('/private/tmp/voxshift-formant-lab/measurements/formant-baseline-48000-128')
INPUT_ROOT = ROOT/'measurements/vocal-inputs'
PROBES = study.DEV + study.HELDOUT
MACROS = {'VOXSHIFT_EXPERIMENTAL_FORMANT': (2,), 'F100_EPOCH': range(4),
          'F100_TAPER': range(3), 'F100_SUPPORT': range(3), 'F100_INTERPOLATION': range(2)}
METRICS = ('residual_rms_dbfs', 'spectral_magnitude_rmse_db')


def load_candidate(path, identifier):
    manifest = study.read_json(path)
    identifier = identifier.upper().removeprefix('A')
    if not identifier.isdigit():
        raise ValueError('candidate-id must be an assigned number or A-prefixed ID')
    matches = [c for c in manifest['candidates'] if int(c['agent_number']) == int(identifier)]
    if len(matches) != 1:
        raise ValueError('candidate-id must identify exactly one declared candidate')
    candidate = matches[0]
    definitions = candidate['definitions']
    if set(definitions) != set(MACROS) or any(
            isinstance(definitions[k], bool) or not isinstance(definitions[k], int)
            or definitions[k] not in choices for k, choices in MACROS.items()):
        raise ValueError('candidate has unsupported or missing F100 definitions')
    return candidate


def finite_tree(value):
    if isinstance(value, dict):
        return all(finite_tree(v) for v in value.values())
    if isinstance(value, list):
        return all(finite_tree(v) for v in value)
    return not isinstance(value, float) or math.isfinite(value)


def aggregate(result, baseline):
    """VoxShift policy: signed changes in dB, lower is better; no fitted metrics."""
    expected = {p+'/'+study.case_name(f) for p in PROBES
                for f in map(float, study.FORMANTS.split(','))}
    old = {r['id']: r for r in baseline['rows']}
    new = {r['id']: r for r in result['rows']}
    if len(baseline['rows']) != 42 or len(result['rows']) != 42 or set(old) != expected or set(new) != expected:
        raise ValueError('baseline and candidate must each contain the exact 42-case matrix')
    rows = []
    for identifier in sorted(expected):
        row, previous = new[identifier], old[identifier]
        if row['settings'] != previous['settings'] or row['reference_settings'] != previous['reference_settings']:
            raise ValueError('baseline/candidate control mismatch: '+identifier)
        natural = identifier.split('/')[0].startswith('user-')
        item = {'id': identifier, 'split': 'development', 'class': 'natural_voice' if natural else 'diagnostic',
                'weight': 1/28 if natural else 1/56, 'metrics_finite': finite_tree(row),
                'baseline_metrics_finite': finite_tree(previous)}
        for view in ('raw', 'fixed_delay'):
            changes = {key: row[view][key]-previous[view][key] for key in METRICS}
            item[view] = {'candidate': row[view], 'baseline': previous[view], 'change_db': changes,
                          'score_db': .5*sum(changes.values())}
        rows.append(item)
    if not all(r['metrics_finite'] and r['baseline_metrics_finite'] for r in rows):
        raise ValueError('nonfinite candidate or baseline metrics; no rankable score')
    summary = {}
    for view in ('raw', 'fixed_delay'):
        scores = [r[view]['score_db'] for r in rows]
        summary[view] = {'weighted_score_db': sum(r['weight']*r[view]['score_db'] for r in rows),
            'worst_score_db': max(scores), 'p90_score_db': float(np.percentile(scores,90)),
            'worst_case': max(rows,key=lambda r:r[view]['score_db'])['id'],
            'weighted_change_db': {k:sum(r['weight']*r[view]['change_db'][k] for r in rows) for k in METRICS},
            'change_distribution_db': {k:{'worst':max(r[view]['change_db'][k] for r in rows),
                'p90':float(np.percentile([r[view]['change_db'][k] for r in rows],90))} for k in METRICS},
            'per_probe_score_db': {p:float(np.mean([r[view]['score_db'] for r in rows if r['id'].startswith(p+'/')]))
                                   for p in PROBES}}
    return {'case_count':42, 'all_metrics_finite':True, 'all_audio_finite':True,
            'audio_finite_evidence':'DSP Lab render_float32 and read_float32_stereo reject nonfinite samples',
            'score_policy':'0.5*(candidate minus baseline residual RMS dBFS + candidate minus baseline spectral magnitude RMSE dB); lower is better',
            'weight_policy':'50% natural voices equally; 50% four diagnostic probes equally; all seven formants equally',
            'selection_score':'fixed_delay.weighted_score_db', 'aggregate':summary, 'rows':rows}


def run(args):
    baseline_path = Path(getattr(args, 'baseline', BASELINE))
    input_root = Path(getattr(args, 'input_root', INPUT_ROOT))
    candidate = load_candidate(args.candidates, args.candidate_id)
    definitions = [f'{k}={v}' for k,v in candidate['definitions'].items()]
    plan = {'candidate':candidate, 'definitions':definitions, 'source_project':str(args.project_dir.resolve()),
            'baseline':str(baseline_path), 'inputs':[str(input_root/f'vocal-{i}.wav') for i in range(2)],
            'rate':48000, 'block':128, 'formant_semitones':list(map(float,study.FORMANTS.split(','))),
            'probes':list(PROBES), 'pair_count':42, 'calibration_pairs':1,
            'split':'development', 'fresh_validation':False, 'new_reference_capture':False,
            'policy':study.POLICY, 'dsp_lab':toolchain()}
    if args.plan:
        print(json.dumps(plan,indent=2));return plan
    if args.output is None:
        raise ValueError('--output is required unless --plan is selected')
    project = args.project_dir.resolve(strict=True)
    baseline = study.read_json(baseline_path/'summary.json')
    if baseline['rate'] != 48000 or baseline['block'] != 128:
        raise ValueError('archived baseline must be 48000 Hz / 128 frames')
    root = args.output.resolve()
    root.mkdir(parents=True,exist_ok=False)
    try:
        scratch = root/'project'
        scratch.mkdir()
        before = bundle_hashes(project/'src')
        manifest_hash = sha256(project/'plugin.json')
        shutil.copytree(project/'src',scratch/'src')
        shutil.copy2(project/'plugin.json',scratch/'plugin.json')
        if before != bundle_hashes(scratch/'src') or before != bundle_hashes(project/'src') or manifest_hash != sha256(scratch/'plugin.json') or manifest_hash != sha256(project/'plugin.json'):
            raise ValueError('source changed during snapshot; retry after source owner freezes it')
        shutil.copy2(args.candidates,root/'candidates.json')
        if load_candidate(root/'candidates.json',args.candidate_id) != candidate:
            raise ValueError('candidate manifest changed during snapshot')
        source_files = sorted(p for p in scratch.rglob('*') if p.is_file())
        framework = bundle_hashes(ROOT/'framework')
        sdk_path = ROOT/'scripts/build.py'
        frozen = {**plan, 'candidate_manifest_sha256':sha256(root/'candidates.json'),
                  'source_sha256':{str(p.relative_to(root)):sha256(p) for p in source_files},
                  'framework_sha256':framework, 'sdk_builder_sha256':sha256(sdk_path),
                  'adapter_sha256':sha256(__file__), 'baseline_summary_sha256':sha256(baseline_path/'summary.json'),
                  'input_sha256':{p:sha256(p) for p in plan['inputs']},
                  'build_arguments':['--target','native','--toolchain','gcc','--native-toolchain','system']}
        write_json(root/'frozen.json',frozen)
        sys.path.insert(0,str(ROOT/'scripts'))
        spec = importlib.util.spec_from_file_location('f100_sdk_build',sdk_path)
        sdk = importlib.util.module_from_spec(spec);spec.loader.exec_module(sdk)
        build_args = sdk.parse_args([str(scratch),'--target','native','--toolchain','gcc','--native-toolchain','system',
                                    *[a for d in definitions for a in ('--define',d)]])
        binary = scratch/'build/native'/('voxshift'+SUFFIX)
        with (root/'build.log').open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            builder = sdk.Builder(build_args,str(scratch),sdk.load_manifest(str(scratch)))
            if not builder.build_native(str(binary)):
                raise RuntimeError('SDK native builder did not create a candidate')
        if framework != bundle_hashes(ROOT/'framework') or frozen['sdk_builder_sha256'] != sha256(sdk_path):
            raise ValueError('SDK inputs changed during compilation')
        if any(sha256(p) != frozen['source_sha256'][str(p.relative_to(root))] for p in source_files):
            raise ValueError('snapshot changed during compilation')
        write_json(root/'build.json',{'candidate_sha256':sha256(binary), 'definitions':definitions,
            'compiler':builder.system_cxx, 'host_sim':'not invoked: existing ctypes ABI renderer; no shared host_sim writes'})
        study_args = SimpleNamespace(rate=48000,block=128,formants=study.FORMANTS,split='all',probes=None,
            input=[Path(p) for p in plan['inputs']],plan=False,candidate=binary,reference=REFERENCE,
            reuse_reference=baseline_path,output=root/'study',candidate_source=source_files,candidate_define=definitions)
        # DSP Lab owns scheduling. One assigned candidate per CLI invocation; campaign callers set concurrency.
        result = next(completed_cases(study.run,[study_args],jobs=1))
        report = {**frozen, **aggregate(result,baseline), 'status':'measured_development',
                  'candidate_sha256':sha256(binary), 'study_summary_sha256':sha256(root/'study/summary.json'),
                  'historical_split_note':'All prior data are development. Historical heldout labels in reused study reports confer no validation status.',
                  'conclusion':'Development reference-fidelity measurements only; no listening or sonic identity verdict.'}
        write_json(root/'summary.json',report)
        print(json.dumps({'candidate_id':candidate['candidate_id'],'summary':str(root/'summary.json'),
                          'score_db':report['aggregate']['fixed_delay']['weighted_score_db']},indent=2))
        return report
    except Exception as error:
        write_json(root/'failure.json',{'status':'failed','candidate_id':candidate['candidate_id'],
                                      'all_audio_finite':False,'rankable':False,'error':str(error)})
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-id',required=True,help='assigned number, e.g. 009 or A009')
    parser.add_argument('--candidates',type=Path,default=ROOT/'evidence/formant-100/candidates.json')
    parser.add_argument('--project-dir',type=Path,default=ROOT/'plugins/VoxShift',help='source project with src/ and plugin.json')
    parser.add_argument('--baseline',type=Path,default=BASELINE,help='archived 42-case development study')
    parser.add_argument('--input-root',type=Path,default=ROOT/'measurements/vocal-inputs',help='directory containing vocal-0.wav and vocal-1.wav')
    parser.add_argument('--output',type=Path,help='fresh output directory, never reused')
    parser.add_argument('--plan',action='store_true',help='print matrix only; no build, output, or plugin loading')
    args = parser.parse_args()
    try:
        run(args)
    except Exception as error:
        parser.exit(1,f'{type(error).__name__}: {error}\n')


if __name__ == '__main__':
    main()
