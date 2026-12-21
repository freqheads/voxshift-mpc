#!/usr/bin/env python3
"""One predeclared F300 candidate on both archived development suites."""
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
import formant300_models as models
from formant100 import finite_tree
from run import ROOT, REFERENCE, SUFFIX, reference_controls

COMPARATORS = Path('/private/tmp/voxshift-f300-comparators')
SUITES = {
    'f100': {'archive': Path('/private/tmp/voxshift-f100-fresh-reference'),
             'manifest': Path('/private/tmp/voxshift-f100-private-validation/manifest.json'), 'inputs':6, 'natural':4},
    'f200': {'archive': Path('/private/tmp/voxshift-f200-fresh-reference'),
             'manifest': Path('/private/tmp/voxshift-f200-private-validation/manifest.json'), 'inputs':8, 'natural':6},
}
METRICS = ('residual_rms_dbfs', 'spectral_magnitude_rmse_db')
VIEWS = ('raw', 'fixed_delay')


def validate_matrix(summary, suite):
    spec = SUITES[suite]
    probes = tuple(f'user-{i:02}' for i in range(spec['inputs']))
    expected = {p+'/'+study.case_name(float(f)) for p in probes for f in study.FORMANTS.split(',')}
    rows = summary['rows']
    if (summary['rate'],summary['block']) != (48000,128) or len(rows)!=len(expected) or {r['id'] for r in rows}!=expected:
        raise ValueError('Incomplete '+suite+' matrix; no rankable score')
    for row in rows:
        if row['id'].split('/',1)[1] != study.case_name(row['settings']['Formant']):
            raise ValueError('Physical formant and case identifier differ')
        if row['reference_settings'] != reference_controls(study.controls(row['settings']['Formant'])):
            raise ValueError('Reference control readback differs')
        if row['settings'] != study.controls(row['settings']['Formant']):
            raise ValueError('Isolated formant controls changed')
        if not finite_tree(row) or any(not np.isfinite(row[v][m]) for v in VIEWS for m in METRICS):
            raise ValueError('Nonfinite metrics; no rankable score')
    return {r['id']: r for r in rows}


def aggregate(results, comparators):
    """Equal ten natural inputs x six shifts; raw/neutral/diagnostic separate."""
    rows=[]
    for suite, result in results.items():
        current=validate_matrix(result,suite)
        for summary in comparators[suite].values():
            if result.get('reference_sha256')!=summary.get('reference_sha256'):
                raise ValueError('Reference bundle identity differs: '+suite)
        old={label:validate_matrix(summary,suite) for label,summary in comparators[suite].items()}
        for identifier,row in sorted(current.items()):
            for baseline in old.values():
                other=baseline[identifier]
                if row['settings']!=other['settings'] or row['reference_settings']!=other['reference_settings']:
                    raise ValueError('Comparator controls changed: '+suite+'/'+identifier)
            probe=identifier.split('/')[0]
            item={'id':suite+'/'+identifier, 'suite':suite, 'probe':probe,
                  'settings':row['settings'], 'split':'development',
                  'actual_input_class':'natural' if int(probe[-2:])<SUITES[suite]['natural'] else 'synthetic'}
            for view in VIEWS:
                item[view]={'candidate':row[view]}
                for label,baseline in old.items():
                    delta={m:row[view][m]-baseline[identifier][view][m] for m in METRICS}
                    item[view]['vs_'+label]={'change_db':delta,'mixed_score_db':sum(delta.values())/2}
            rows.append(item)
    def group(selected,view,label):
        key='vs_'+label
        means={m:float(np.mean([r[view][key]['change_db'][m] for r in selected])) for m in METRICS}
        return {'case_count':len(selected),'mean_change_db':means,
                'dR_db':means[METRICS[0]],'dS_db':means[METRICS[1]],
                'mixed_score_db':sum(means.values())/2,
                'worst_metric_regressions':{m:{'id':max(selected,key=lambda r:r[view][key]['change_db'][m])['id'],
                    'change_db':max(r[view][key]['change_db'][m] for r in selected),
                    'regression_count':sum(r[view][key]['change_db'][m]>0 for r in selected)} for m in METRICS},
                'worst_mixed':max(({'id':r['id'],'change_db':r[view][key]['mixed_score_db']} for r in selected),key=lambda r:r['change_db']),
                'per_input_mixed_score_db':{name:float(np.mean([r[view][key]['mixed_score_db'] for r in selected if r['suite']+'/'+r['probe']==name]))
                    for name in sorted({r['suite']+'/'+r['probe'] for r in selected})}}
    aggregates={}
    for subset in ('shifted','neutral','all'):
        members=[r for r in rows if subset=='all' or (r['settings']['Formant']!=0)==(subset=='shifted')]
        aggregates[subset]={}
        for view in VIEWS:
            aggregates[subset][view]={}
            for label in ('original','B088'):
                groups={kind:group([r for r in members if r['actual_input_class']==kind],view,label) for kind in ('natural','synthetic')}
                groups['all']=group(members,view,label)
                groups['by_suite']={suite:{kind:group([r for r in members if r['suite']==suite and r['actual_input_class']==kind],view,label)
                    for kind in ('natural','synthetic')} for suite in SUITES}
                groups['natural_mixed_score_db']=groups['natural']['mixed_score_db']
                aggregates[subset][view]['vs_'+label]=groups
    primary=aggregates['shifted']['fixed_delay']['vs_B088']['natural']
    return {'case_count':98,'natural_input_count':10,'diagnostic_input_count':4,
            'rankable':True,'all_metrics_finite':True,'all_audio_finite':True,
            'audio_finite_evidence':'DSP Lab render_float32 and read_float32_stereo reject nonfinite samples',
            'selection_score':'aggregate.shifted.fixed_delay.vs_B088.natural.mixed_score_db',
            'score_db':primary['mixed_score_db'],'dR_db':primary['dR_db'],'dS_db':primary['dS_db'],
            'score_policy':'0.5*(residual RMS dBFS change + spectral magnitude RMSE dB change); descriptive dB objective, lower improves; no equivalence threshold',
            'weight_policy':'Ten natural inputs equally, each six nonzero formants equally (60 cases). Neutral and four diagnostics separate. Suite means also retained; no equal-suite weighting.',
            'aggregate':aggregates,'rows':rows}



def validate_comparator_check(check):
    """Require the root's complete old/new comparator replay, without recapture."""
    expected={(label,suite,f'user-{i:02}/'+study.case_name(float(formant)))
              for label in ('original','B088') for suite,spec in SUITES.items()
              for i in range(spec['inputs']) for formant in study.FORMANTS.split(',')}
    rows=check['rows']
    identities={(r['comparator'],r['suite'],r['id']) for r in rows}
    if (check['cases']!=196 or len(rows)!=196 or identities!=expected or
            check['all_samples_byte_equal'] is not True or
            any(r['samples_byte_equal'] is not True for r in rows)):
        raise ValueError('Incomplete or unequal comparator byte check; cannot rank')


def load_candidate(manifest_path, identifier):
    manifest = study.read_json(manifest_path)
    candidates = manifest['candidates']
    if len(candidates) != 80 or len({c['candidate_id'] for c in candidates}) != 80:
        raise ValueError('Manifest must predeclare exactly 80 unique candidates')
    if manifest.get('protocol') != 'f300-integrated-epoch-independent-read-phase-v1':
        raise ValueError('Unsupported campaign protocol')
    declared = [{k:v for k,v in c.items() if k != 'project_dir'} for c in candidates]
    if declared != models.grid():
        raise ValueError('Manifest is not the predeclared F300 grid')
    matches = [c for c in candidates if c['candidate_id'].upper() == identifier.upper()]
    if len(matches) != 1:
        raise ValueError('candidate-id must select one predeclared candidate')
    return manifest, matches[0]


def run(args):
    manifest, candidate = load_candidate(args.manifest, args.candidate_id)
    suite_inputs={}
    suite_manifests={}
    for suite,spec in SUITES.items():
        entries=study.read_json(spec['manifest'])['inputs']
        if len(entries)!=spec['inputs'] or [e['kind']=='dry_vocal' for e in entries]!=[True]*spec['natural']+[False]*(spec['inputs']-spec['natural']):
            raise ValueError('Historical input classes changed: '+suite)
        suite_manifests[suite]=entries
        suite_inputs[suite]=[Path(e['prepared_path']) for e in entries]
    inputs=[p for members in suite_inputs.values() for p in members]
    project_dir = args.project_dir or Path(candidate['project_dir'])
    definitions = candidate.get('definitions', {})
    if not isinstance(definitions, dict) or any(not isinstance(k,str) or not isinstance(v,int) or isinstance(v,bool) for k,v in definitions.items()):
        raise ValueError('Definitions must be an integer macro mapping')
    defines = [f'{k}={v}' for k,v in sorted(definitions.items())]
    plan={'candidate':candidate,'definitions':defines,'rate':48000,'block':128,
        'formant_semitones':list(map(float,study.FORMANTS.split(','))),
        'pair_count':98,'calibration_pairs':2,'split':'development','new_reference_capture':False,
        'policy':study.POLICY,'comparator_root':str(args.comparators.resolve()),
        'suites':{name:{**{k:str(v) if isinstance(v,Path) else v for k,v in spec.items()},
                 'probes':[f'user-{i:02}' for i in range(spec['inputs'])],
                 'comparators':{label:str(args.comparators/label/name/'summary.json') for label in ('original','B088')}} for name,spec in SUITES.items()},
        'source_project':str(project_dir.resolve()),
        'selection_score':'60 shifted natural cases; fixed-delay mixed dB change relative B088',
        'dsp_lab':toolchain()}
    if args.plan:
        print(json.dumps(plan,indent=2)); return plan
    if args.output is None:
        raise ValueError('--output is required unless --plan is selected')
    root = args.output.resolve(); root.mkdir(parents=True,exist_ok=False)
    try:
        comparators={}
        evidence_paths=[args.comparators/'development-byte-check.json']
        validate_comparator_check(study.read_json(evidence_paths[0]))
        comparator_builds={}
        for label in ('original','B088'):
            provenance_path=args.comparators/label/'build-provenance.json'
            provenance=study.read_json(provenance_path)
            if sha256(Path(provenance['binary']))!=provenance['binary_sha256']:
                raise ValueError('Comparator binary hash mismatch: '+label)
            for path,digest in provenance['source_sha256'].items():
                if sha256(Path(path))!=digest:
                    raise ValueError('Comparator source hash mismatch: '+label)
            evidence_paths.extend([provenance_path,Path(provenance['binary'])])
            for archive_key in ('source_archive','framework_archive','sdk_archive'):
                archive=provenance[archive_key]
                if sha256(Path(archive['path']))!=archive['sha256']:
                    raise ValueError('Comparator archive hash mismatch: '+label)
                evidence_paths.append(Path(archive['path']))
            comparator_builds[label]=provenance
        for suite,spec in SUITES.items():
            comparators[suite]={}
            evidence_paths.extend([spec['archive']/'summary.json',spec['manifest']])
            for label in ('original','B088'):
                path=args.comparators/label/suite/'summary.json'
                summary=study.read_json(path)
                validate_matrix(summary,suite)
                if summary['candidate_sha256']!=comparator_builds[label]['binary_sha256']:
                    raise ValueError('Comparator study/build binary mismatch: '+label+'/'+suite)
                if [e['sha256'] for e in summary['user_inputs']] != [e['prepared_sha256'] for e in suite_manifests[suite]]:
                    raise ValueError('Comparator input linkage differs: '+str(path))
                comparators[suite][label]=summary
                evidence_paths.append(path)
            for path,entry in zip(suite_inputs[suite],suite_manifests[suite]):
                if sha256(path)!=entry['prepared_sha256']:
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
        sdk_sources={str(p.relative_to(ROOT/'scripts')):sha256(p) for p in (ROOT/'scripts').rglob('*')
                     if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}
        frozen={**plan, 'manifest_sha256':sha256(root/'manifest.json'), 'model_provenance_sha256':sha256(root/'model-provenance.json'),
            'generator_sha256':sha256(Path(models.__file__)),
            'comparator_builds':comparator_builds,
            'source_sha256':{str(p.relative_to(root)):sha256(p) for p in sources},
            'framework_sha256':framework, 'sdk_builder_sha256':sha256(sdk_path),'sdk_scripts_sha256':sdk_sources,
            'adapter_sha256':{str(p.relative_to(ROOT)):sha256(p) for p in [Path(__file__),ROOT/'comparison/formant_study.py',ROOT/'comparison/candidate_host.py',ROOT/'comparison/run.py']},
            'pin_sha256':sha256(ROOT/'requirements-dsp-lab.txt'),
            'historical_sha256':{str(p):sha256(p) for p in evidence_paths},
            'input_sha256':{str(p):sha256(p) for p in inputs}}
        write_json(root/'frozen.json',frozen)
        sys.path.insert(0,str(ROOT/'scripts'))
        spec=importlib.util.spec_from_file_location('f300_sdk_build',sdk_path)
        sdk=importlib.util.module_from_spec(spec);spec.loader.exec_module(sdk)
        build_args=sdk.parse_args([str(scratch),'--target','native','--toolchain','gcc','--native-toolchain','system',*[a for d in defines for a in ('--define',d)]])
        build_argv=[str(scratch),'--target','native','--toolchain','gcc','--native-toolchain','system',*[a for d in defines for a in ('--define',d)]]
        binary=scratch/'build/native'/('voxshift'+SUFFIX)
        with (root/'build.log').open('w') as log, contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            builder=sdk.Builder(build_args,str(scratch),sdk.load_manifest(str(scratch)))
            if not builder.build_native(str(binary)):
                raise RuntimeError('SDK native build failed')
        compiler_command=shlex.split(builder.system_cxx) if isinstance(builder.system_cxx,str) else list(builder.system_cxx)
        compiler_version=subprocess.run([*compiler_command,'--version'],check=True,capture_output=True,text=True).stdout
        compiler_path=Path(shutil.which(compiler_command[0])).resolve(strict=True)
        write_json(root/'build.json',{'candidate_sha256':sha256(binary),'definitions':defines,
            'build_argv':build_argv,'compiler':builder.system_cxx,'compiler_version':compiler_version,'compiler_path':str(compiler_path),'compiler_sha256':sha256(compiler_path),'host_sim':'not invoked; existing isolated ctypes ABI worker'})
        results={}
        for suite,spec in SUITES.items():
            results[suite]=study.run(SimpleNamespace(rate=48000,block=128,formants=study.FORMANTS,split='all',
                probes=','.join(f'user-{i:02}' for i in range(spec['inputs'])),input=suite_inputs[suite],
                plan=False,candidate=binary,reference=REFERENCE,reuse_reference=spec['archive'],
                output=root/'studies'/suite,candidate_source=sources,candidate_define=defines))
        offsets={r['calibration']['candidate_offset_frames'] for r in results.values()}
        if len(offsets)!=1:
            raise ValueError('Same binary produced different suite calibration offsets; cannot rank')
        if framework != bundle_hashes(ROOT/'framework') or frozen['sdk_builder_sha256'] != sha256(sdk_path) or any(sha256(p)!=frozen['source_sha256'][str(p.relative_to(root))] for p in sources):
            raise ValueError('Build/source inputs changed during execution')
        for relative,digest in sdk_sources.items():
            if sha256(ROOT/'scripts'/relative)!=digest:
                raise ValueError('SDK sources changed during execution')
        for relative,digest in frozen['adapter_sha256'].items():
            if sha256(ROOT/relative)!=digest:
                raise ValueError('Adapter changed during execution')
        if sha256(Path(models.__file__))!=frozen['generator_sha256'] or sha256(ROOT/'requirements-dsp-lab.txt')!=frozen['pin_sha256']:
            raise ValueError('Generator or DSP Lab pin changed during execution')
        for path, digest in {**frozen['input_sha256'],**frozen['historical_sha256']}.items():
            if sha256(path)!=digest: raise ValueError('Historical evidence changed during execution')
        measurements=aggregate(results,comparators)
        for row in measurements['rows']:
            suite,case=row['id'].split('/',1)
            directory=root/'studies'/suite/case
            row['audio_sha256']={
                'input':study.read_json(directory/'candidate-manifest.json')['input_sha256'],
                'candidate':sha256(directory/'candidate.wav'),
                'reference':sha256(directory/'reference/output.wav')}
            row['capture_manifest_sha256']={
                'candidate':sha256(directory/'candidate-manifest.json'),
                'reference':sha256(directory/'reference/manifest.json')}
        measurements['worst_shifted_metric_regression_vs_B088_db']=max(
            measurements['aggregate']['shifted']['fixed_delay']['vs_B088']['all']['worst_metric_regressions'][m]['change_db'] for m in METRICS)
        report={**frozen, **measurements,'status':'measured_development',
            'candidate_sha256':sha256(binary),'build_provenance_sha256':sha256(root/'build.json'),'study_summary_sha256':{suite:sha256(root/'studies'/suite/'summary.json') for suite in SUITES},
            'calibration':{suite:result['calibration'] for suite,result in results.items()},
            'historical_split_note':'All F100 and F200 inputs/results, including formerly reserved data, are DEVELOPMENT; archived labels do not confer validation status.',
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
    parser.add_argument('--manifest',type=Path,required=True,help='predeclared 80-candidate manifest')
    parser.add_argument('--project-dir',type=Path,help='generated source project; defaults to candidate project_dir')
    parser.add_argument('--output',type=Path,help='fresh directory; required except --plan')
    parser.add_argument('--comparators',type=Path,default=COMPARATORS,help='fresh known-source original/B088 comparator root; each contains f100 and f200 summaries')
    parser.add_argument('--plan',action='store_true',help='print policy without build or hosting')
    args=parser.parse_args()
    try: run(args)
    except Exception as error: parser.exit(1,f'{type(error).__name__}: {error}\n')


if __name__=='__main__': main()
