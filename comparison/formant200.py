#!/usr/bin/env python3
"""One predeclared F200 candidate, measured only on historical development audio."""
import argparse
import contextlib
import importlib.util
import json
from pathlib import Path
import shutil
import shlex
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
import formant_study as study
import formant200_models as models
from formant100 import finite_tree
from run import ROOT, REFERENCE, SUFFIX

ARCHIVE = Path('/private/tmp/voxshift-f100-fresh-reference')
B088 = Path('/private/tmp/voxshift-f100-validation/B088/summary.json')
INPUT_MANIFEST = Path('/private/tmp/voxshift-f100-private-validation/manifest.json')
PROBES = tuple(f'user-{i:02}' for i in range(6))
METRICS = ('residual_rms_dbfs', 'spectral_magnitude_rmse_db')
VIEWS = ('raw', 'fixed_delay')


def validate_matrix(summary):
    expected = {p+'/'+study.case_name(float(f)) for p in PROBES for f in study.FORMANTS.split(',')}
    rows = summary['rows']
    if summary['rate'] != 48000 or summary['block'] != 128 or len(rows) != 42 or {r['id'] for r in rows} != expected:
        raise ValueError('Expected exact historical 42-case matrix at 48000 Hz / 128 frames')
    for row in rows:
        if row['settings'] != study.controls(row['settings']['Formant']):
            raise ValueError('Isolated formant controls changed')
        if not finite_tree(row) or any(not np.isfinite(row[v][m]) for v in VIEWS for m in METRICS):
            raise ValueError('Nonfinite metrics; no rankable score')
    return {r['id']: r for r in rows}


def aggregate(result, original, previous):
    """Signed mixed dB changes; equal voices/formants, then optional equal classes."""
    current, baseline, b088 = map(validate_matrix, (result, original, previous))
    rows = []
    for identifier, row in sorted(current.items()):
        for old in (baseline[identifier], b088[identifier]):
            if row['settings'] != old['settings'] or row['reference_settings'] != old['reference_settings']:
                raise ValueError('Historical control mismatch: '+identifier)
        item = {'id':identifier, 'settings':row['settings'], 'split':'development',
                'actual_input_class':'natural' if identifier.split('/')[0] in PROBES[:4] else 'synthetic'}
        for view in VIEWS:
            item[view] = {'candidate':row[view]}
            for label, old in [('original', baseline), ('B088', b088)]:
                delta = {m:row[view][m]-old[identifier][view][m] for m in METRICS}
                item[view]['vs_'+label] = {'change_db':delta, 'mixed_score_db':sum(delta.values())/2}
        rows.append(item)
    aggregates = {}
    for subset in ('shifted', 'neutral', 'all'):
        selected = [r for r in rows if subset == 'all' or (r['settings']['Formant'] != 0) == (subset == 'shifted')]
        aggregates[subset] = {}
        for view in VIEWS:
            aggregates[subset][view] = {}
            for label in ('original', 'B088'):
                key = 'vs_'+label
                classes = {c:[r for r in selected if r['actual_input_class']==c] for c in ('natural','synthetic')}
                means = {c:{m:float(np.mean([r[view][key]['change_db'][m] for r in members])) for m in METRICS} for c,members in classes.items()}
                balanced = {m:sum(means[c][m] for c in classes)/2 for m in METRICS}
                worst = {m:{'id':max(selected,key=lambda r:r[view][key]['change_db'][m])['id'],
                            'change_db':max(r[view][key]['change_db'][m] for r in selected),
                            'regression_count':sum(r[view][key]['change_db'][m]>0 for r in selected)} for m in METRICS}
                aggregates[subset][view][key] = {'natural_change_db':means['natural'],
                    'synthetic_change_db':means['synthetic'], 'class_balanced_change_db':balanced,
                    'natural_mixed_score_db':sum(means['natural'].values())/2,
                    'class_balanced_mixed_score_db':sum(balanced.values())/2, 'worst_metric_regressions':worst,
                    'per_probe_mixed_score_db':{p:float(np.mean([r[view][key]['mixed_score_db'] for r in selected if r['id'].startswith(p+'/')])) for p in PROBES}}
    return {'case_count':42, 'all_metrics_finite':True, 'all_audio_finite':True, 'rankable':True,
            'audio_finite_evidence':'DSP Lab render_float32 and read_float32_stereo reject nonfinite samples',
            'selection_score':'aggregate.shifted.fixed_delay.vs_B088.natural_mixed_score_db',
            'score_db':aggregates['shifted']['fixed_delay']['vs_B088']['natural_mixed_score_db'],
            'score_policy':'0.5*(residual RMS dBFS change + spectral magnitude RMSE dB change); lower improves; mixed descriptive dB objective, no equivalence threshold',
            'weight_policy':'Primary: four natural inputs equally, six nonzero formants equally; class-balanced: 50% natural / 50% synthetic, equal inputs and formants within class; neutral separate',
            'aggregate':aggregates, 'rows':rows}


def load_candidate(manifest_path, identifier):
    manifest = study.read_json(manifest_path)
    candidates = manifest['candidates']
    if len(candidates) != 84 or len({c['candidate_id'] for c in candidates}) != 84:
        raise ValueError('Manifest must predeclare exactly 84 unique candidates')
    if manifest.get('protocol') != 'f200-grain-phase-support-gain-v1':
        raise ValueError('Unsupported campaign protocol')
    declared = [{k:v for k,v in c.items() if k != 'project_dir'} for c in candidates]
    if declared != models.grid():
        raise ValueError('Manifest is not the predeclared F200 grid')
    matches = [c for c in candidates if c['candidate_id'].upper() == identifier.upper()]
    if len(matches) != 1:
        raise ValueError('candidate-id must select one predeclared candidate')
    return manifest, matches[0]


def run(args):
    manifest, candidate = load_candidate(args.manifest, args.candidate_id)
    inputs_manifest = study.read_json(INPUT_MANIFEST)
    inputs = [Path(e['prepared_path']) for e in inputs_manifest['inputs']]
    if len(inputs) != 6 or [e['kind']=='dry_vocal' for e in inputs_manifest['inputs']] != [True]*4+[False]*2:
        raise ValueError('Historical input classes changed')
    project_dir = args.project_dir or Path(candidate['project_dir'])
    definitions = candidate.get('definitions', {})
    if not isinstance(definitions, dict) or any(not isinstance(k,str) or not isinstance(v,int) or isinstance(v,bool) for k,v in definitions.items()):
        raise ValueError('Definitions must be an integer macro mapping')
    defines = [f'{k}={v}' for k,v in sorted(definitions.items())]
    plan = {'candidate':candidate, 'definitions':defines, 'rate':48000, 'block':128,
        'probes':list(PROBES), 'formant_semitones':list(map(float,study.FORMANTS.split(','))),
        'pair_count':42,'calibration_pairs':1, 'split':'development', 'new_reference_capture':False,
        'policy':study.POLICY, 'archive':str(ARCHIVE), 'prior_B088_summary':str(B088),
        'historical_input_manifest':str(INPUT_MANIFEST), 'source_project':str(project_dir.resolve()),
        'selection_score':'shifted fixed-delay natural-voice mixed dB change relative B088', 'dsp_lab':toolchain()}
    if args.plan:
        print(json.dumps(plan,indent=2)); return plan
    if args.output is None:
        raise ValueError('--output is required unless --plan is selected')
    root = args.output.resolve(); root.mkdir(parents=True,exist_ok=False)
    try:
        original, previous = study.read_json(ARCHIVE/'summary.json'), study.read_json(B088)
        validate_matrix(original); validate_matrix(previous)
        for summary in (original, previous):
            if [e['sha256'] for e in summary['user_inputs']] != [e['prepared_sha256'] for e in inputs_manifest['inputs']]:
                raise ValueError('Historical summary input linkage differs')
        for path, entry in zip(inputs, inputs_manifest['inputs']):
            if sha256(path) != entry['prepared_sha256']:
                raise ValueError('Historical input hash mismatch')
        project = project_dir.resolve(strict=True)
        model = study.read_json(project/'model-provenance.json')
        if model['declaration'] != candidate or model['generator_sha256'] != sha256(Path(models.__file__)):
            raise ValueError('Generated project declaration/generator mismatch')
        if model['manifest_sha256'] != sha256(project/'plugin.json') or model['source_sha256'] != {'src/'+k:v for k,v in bundle_hashes(project/'src').items()}:
            raise ValueError('Generated project source hashes differ')
        scratch=root/'project'; scratch.mkdir()
        before=bundle_hashes(project/'src'); plugin_hash=sha256(project/'plugin.json')
        shutil.copytree(project/'src',scratch/'src'); shutil.copy2(project/'plugin.json',scratch/'plugin.json')
        if before != bundle_hashes(scratch/'src') or before != bundle_hashes(project/'src') or plugin_hash != sha256(scratch/'plugin.json'):
            raise ValueError('Project changed during snapshot')
        shutil.copy2(args.manifest,root/'manifest.json')
        if study.read_json(root/'manifest.json') != manifest:
            raise ValueError('Manifest changed during snapshot')
        shutil.copy2(project/'model-provenance.json',root/'model-provenance.json')
        sources=sorted(p for p in scratch.rglob('*') if p.is_file())
        sdk_path=ROOT/'scripts/build.py'; framework=bundle_hashes(ROOT/'framework')
        frozen={**plan, 'manifest_sha256':sha256(root/'manifest.json'), 'model_provenance_sha256':sha256(root/'model-provenance.json'),
            'generator_sha256':sha256(Path(models.__file__)),
            'source_sha256':{str(p.relative_to(root)):sha256(p) for p in sources},
            'framework_sha256':framework, 'sdk_builder_sha256':sha256(sdk_path),
            'adapter_sha256':{str(p.relative_to(ROOT)):sha256(p) for p in [Path(__file__),ROOT/'comparison/formant_study.py',ROOT/'comparison/candidate_host.py',ROOT/'comparison/run.py']},
            'pin_sha256':sha256(ROOT/'requirements-dsp-lab.txt'),
            'historical_sha256':{str(p):sha256(p) for p in [ARCHIVE/'summary.json',B088,INPUT_MANIFEST]},
            'input_sha256':{str(p):sha256(p) for p in inputs}}
        write_json(root/'frozen.json',frozen)
        sys.path.insert(0,str(ROOT/'scripts'))
        spec=importlib.util.spec_from_file_location('f200_sdk_build',sdk_path)
        sdk=importlib.util.module_from_spec(spec);spec.loader.exec_module(sdk)
        build_args=sdk.parse_args([str(scratch),'--target','native','--toolchain','gcc','--native-toolchain','system',*[a for d in defines for a in ('--define',d)]])
        binary=scratch/'build/native'/('voxshift'+SUFFIX)
        with (root/'build.log').open('w') as log, contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            builder=sdk.Builder(build_args,str(scratch),sdk.load_manifest(str(scratch)))
            if not builder.build_native(str(binary)):
                raise RuntimeError('SDK native build failed')
        compiler_command=shlex.split(builder.system_cxx) if isinstance(builder.system_cxx,str) else list(builder.system_cxx)
        compiler_version=subprocess.run([*compiler_command,'--version'],check=True,capture_output=True,text=True).stdout
        compiler_path=Path(shutil.which(compiler_command[0])).resolve(strict=True)
        write_json(root/'build.json',{'candidate_sha256':sha256(binary),'definitions':defines,
            'compiler':builder.system_cxx,'compiler_version':compiler_version,'compiler_path':str(compiler_path),'compiler_sha256':sha256(compiler_path),'host_sim':'not invoked; existing isolated ctypes ABI worker'})
        result=study.run(SimpleNamespace(rate=48000,block=128,formants=study.FORMANTS,split='all',
            probes=','.join(PROBES),input=inputs,plan=False,candidate=binary,reference=REFERENCE,
            reuse_reference=ARCHIVE,output=root/'study',candidate_source=sources,candidate_define=defines))
        if framework != bundle_hashes(ROOT/'framework') or frozen['sdk_builder_sha256'] != sha256(sdk_path) or any(sha256(p)!=frozen['source_sha256'][str(p.relative_to(root))] for p in sources):
            raise ValueError('Build/source inputs changed during execution')
        for path, digest in {**frozen['input_sha256'],**frozen['historical_sha256']}.items():
            if sha256(path)!=digest: raise ValueError('Historical evidence changed during execution')
        measurements=aggregate(result,original,previous)
        for row in measurements['rows']:
            directory=root/'study'/row['id']
            row['audio_sha256']={
                'input':study.read_json(directory/'candidate-manifest.json')['input_sha256'],
                'candidate':sha256(directory/'candidate.wav'),
                'reference':sha256(directory/'reference/output.wav')}
            row['capture_manifest_sha256']={
                'candidate':sha256(directory/'candidate-manifest.json'),
                'reference':sha256(directory/'reference/manifest.json')}
        measurements['worst_shifted_metric_regression_vs_B088_db']=max(
            measurements['aggregate']['shifted']['fixed_delay']['vs_B088']['worst_metric_regressions'][m]['change_db'] for m in METRICS)
        report={**frozen, **measurements,'status':'measured_development',
            'candidate_sha256':sha256(binary),'study_summary_sha256':sha256(root/'study/summary.json'),
            'calibration':result['calibration'],
            'historical_split_note':'All original 42 cases and all prior F100 fresh inputs/results are DEVELOPMENT; archived labels do not confer validation status.',
            'conclusion':'Development reference-fidelity measurements only; no listening or sonic identity verdict.'}
        write_json(root/'summary.json',report)
        print(json.dumps({'candidate_id':candidate['candidate_id'],'summary':str(root/'summary.json'),'score_db':report['score_db']},indent=2))
        return report
    except Exception as error:
        write_json(root/'failure.json',{'status':'failed','candidate_id':candidate['candidate_id'],'rankable':False,'error':str(error)})
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-id',required=True)
    parser.add_argument('--manifest',type=Path,required=True,help='predeclared 84-candidate manifest')
    parser.add_argument('--project-dir',type=Path,help='generated source project; defaults to candidate project_dir')
    parser.add_argument('--output',type=Path,help='fresh directory; required except --plan')
    parser.add_argument('--plan',action='store_true',help='print policy without build or hosting')
    args=parser.parse_args()
    try: run(args)
    except Exception as error: parser.exit(1,f'{type(error).__name__}: {error}\n')


if __name__=='__main__': main()
