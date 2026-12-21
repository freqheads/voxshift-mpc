#!/usr/bin/env python3
"""Evaluate one declared affine or peak adaptive-development model using existing APIs.

SDK Builder owns compilation, formant_study/DSP Lab own all audio transport,
reference reuse and metrics; formant300.aggregate owns the unchanged endpoint.
"""
import argparse
import contextlib
import importlib.util
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace

from dsp_lab.provenance import sha256,bundle_hashes,toolchain,write_json
import formant300 as primary
import formant300_affine as affine_models
import formant300_peak_offset as peak_models
import formant_study as study
from run import ROOT,REFERENCE,SUFFIX


def run(args):
    models=peak_models if getattr(args,'family','affine')=='peak' else affine_models
    manifest=study.read_json(args.manifest)
    declarations=[{k:v for k,v in row.items() if k!='project_dir'} for row in manifest['candidates']]
    if manifest['protocol']!=models.PROTOCOL or declarations!=models.grid():
        raise ValueError('Expected exact declared adaptive family')
    selected=[row for row in manifest['candidates'] if row['candidate_id']==args.candidate_id]
    if len(selected)!=1:raise ValueError('Unknown auxiliary model')
    candidate=selected[0];project=Path(candidate['project_dir']).resolve(strict=True)
    model=study.read_json(project/'model-provenance.json')
    if (model['declaration']!=candidate or model['generator_sha256']!=sha256(models.__file__)
            or model['base_generator_sha256']!=sha256(models.base.__file__)
            or model['source_sha256']!={'src/'+k:v for k,v in bundle_hashes(project/'src').items()}
            or model['manifest_sha256']!=sha256(project/'plugin.json')):
        raise ValueError('Auxiliary source/provenance mismatch')
    primary.validate_comparator_check(study.read_json(args.comparators/'development-byte-check.json'))
    comparators={suite:{name:study.read_json(args.comparators/name/suite/'summary.json')
                           for name in ('original','B088')} for suite in primary.SUITES}
    defines=[f'{k}={v}' for k,v in sorted(candidate['definitions'].items())]
    root=args.output.resolve();root.mkdir(parents=True,exist_ok=False)
    try:
        shutil.copytree(project/'src',root/'project/src');shutil.copy2(project/'plugin.json',root/'project/plugin.json')
        shutil.copy2(args.manifest,root/'manifest.json');shutil.copy2(project/'model-provenance.json',root/'model-provenance.json')
        scratch=root/'project';sources=sorted(p for p in scratch.rglob('*') if p.is_file())
        tracked=[*sources,Path(__file__),Path(primary.__file__),Path(study.__file__),
            Path(models.__file__),Path(models.base.__file__),ROOT/'comparison/candidate_host.py',
            ROOT/'comparison/run.py',ROOT/'scripts/build.py',ROOT/'requirements-dsp-lab.txt',args.manifest]
        for name in ('original','B088'):
            tracked.append(args.comparators/name/'build-provenance.json')
            tracked.extend(args.comparators/name/suite/'summary.json' for suite in primary.SUITES)
        tracked.append(args.comparators/'development-byte-check.json')
        inputs={}
        for suite,spec in primary.SUITES.items():
            tracked.extend([spec['manifest'],spec['archive']/'summary.json'])
            entries=study.read_json(spec['manifest'])['inputs']
            inputs[suite]=[Path(e['prepared_path']) for e in entries]
            for path,entry in zip(inputs[suite],entries):
                if sha256(path)!=entry['prepared_sha256']:raise ValueError('Development input differs')
            tracked.extend(inputs[suite])
        identity={str(p.resolve()):sha256(p) for p in tracked};framework=bundle_hashes(ROOT/'framework')
        frozen={'candidate':candidate,'definitions':defines,'split':'development',
            'adaptive_amendment':manifest['adaptive_development_amendment'],
            'generator_sha256':sha256(models.__file__),'source_sha256':{str(p.relative_to(root)):sha256(p) for p in sources},
            'tracked_sha256':identity,'framework_sha256':framework,'dsp_lab':toolchain(),
            'rate':48000,'block':128,'case_count':98,'comparator_root':str(args.comparators)}
        write_json(root/'frozen.json',frozen)
        sys.path.insert(0,str(ROOT/'scripts'))
        spec=importlib.util.spec_from_file_location('f300_affine_sdk',ROOT/'scripts/build.py')
        sdk=importlib.util.module_from_spec(spec);spec.loader.exec_module(sdk)
        argv=[str(scratch),'--target','native','--toolchain','gcc','--native-toolchain','system',
              *[item for d in defines for item in ('--define',d)]]
        binary=scratch/'build/native'/('voxshift'+SUFFIX)
        with (root/'build.log').open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            builder=sdk.Builder(sdk.parse_args(argv),str(scratch),sdk.load_manifest(str(scratch)))
            if not builder.build_native(str(binary)):raise RuntimeError('SDK native build failed')
        write_json(root/'build.json',{'binary_sha256':sha256(binary),'build_argv':argv,'compiler':builder.system_cxx,'host_sim':'not invoked'})
        results={}
        for suite,profile in primary.SUITES.items():
            results[suite]=study.run(SimpleNamespace(rate=48000,block=128,formants=study.FORMANTS,
                input=inputs[suite],probes=','.join(f'user-{i:02}' for i in range(profile['inputs'])),
                split='all',plan=False,candidate=binary,reference=REFERENCE,reuse_reference=profile['archive'],
                output=root/'studies'/suite,candidate_source=sources,candidate_define=defines))
        if len({r['calibration']['candidate_offset_frames'] for r in results.values()})!=1:
            raise ValueError('Suite neutral calibrations differ')
        for path,digest in identity.items():
            if sha256(path)!=digest:raise ValueError('Frozen evaluation input changed: '+path)
        if framework!=bundle_hashes(ROOT/'framework'):raise ValueError('SDK framework changed')
        metrics=primary.aggregate(results,comparators)
        for row in metrics['rows']:
            suite,case=row['id'].split('/',1);directory=root/'studies'/suite/case
            row['audio_sha256']={'input':study.read_json(directory/'candidate-manifest.json')['input_sha256'],
                'candidate':sha256(directory/'candidate.wav'),'reference':sha256(directory/'reference/output.wav')}
            row['capture_manifest_sha256']={'candidate':sha256(directory/'candidate-manifest.json'),'reference':sha256(directory/'reference/manifest.json')}
        report={**frozen,**metrics,'status':'measured_adaptive_development','candidate_sha256':sha256(binary),
            'worst_shifted_metric_regression_vs_B088_db':max(metrics['aggregate']['shifted']['fixed_delay']['vs_B088']['all']['worst_metric_regressions'][m]['change_db'] for m in primary.METRICS),
            'calibration':{s:r['calibration'] for s,r in results.items()},
            'study_summary_sha256':{s:sha256(root/'studies'/s/'summary.json') for s in results},
            'conclusion':'Separate adaptive development outcome; all D outcomes retained; no reserved validation access or identity claim.'}
        write_json(root/'summary.json',report)
        print({'candidate_id':candidate['candidate_id'],'score_db':report['score_db'],'summary':str(root/'summary.json')},flush=True)
        return report
    except Exception as error:
        write_json(root/'failure.json',{'rankable':False,'candidate_id':candidate['candidate_id'],'error':str(error)})
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-id',required=True)
    parser.add_argument('--family',choices=('affine','peak'),default='affine')
    parser.add_argument('--manifest',type=Path,default=Path('/private/tmp/voxshift-f300-affine-models/candidates.json'))
    parser.add_argument('--comparators',type=Path,default=primary.COMPARATORS)
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args())


if __name__=='__main__':main()
