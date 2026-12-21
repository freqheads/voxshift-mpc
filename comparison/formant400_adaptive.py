#!/usr/bin/env python3
"""Thin S-family CLI: common F400 execution or verified exact-parent reuse.

No copied build, host, transport or measurement harness. Reused controls verify
retained files and recompute the same aggregate; they perform zero audio renders.
"""
import argparse
import json
from pathlib import Path
import shutil

from dsp_lab.provenance import bundle_hashes,sha256,toolchain,write_json
import formant400 as driver
import formant400_adaptive_models as models
import formant_study as study


def reuse_control(args):
    """Publish a linked exact-source R control; never rebuild or rerender audio."""
    output=Path(args.output).resolve() if args.output is not None else None
    if not args.plan and output is not None and output.exists():
        raise FileExistsError('Output directory already exists')
    _,manifest,candidate=models.load_candidate(args.manifest,args.candidate_id)
    if not candidate['reuse_only']:raise ValueError('Expected exact R-parent reuse control')
    if args.plan:return driver.run(args,model_loader=models.load_candidate)
    if output is None:raise ValueError('--output is required')
    output.mkdir(parents=True,exist_ok=False)
    try:
        catalog,comparators,inputs,tracked=driver.load_catalog(args.catalog)
        project=Path(candidate['project_dir']);provenance=study.read_json(project/'model-provenance.json')
        source=provenance['source_sha256']
        if (provenance['declaration']!=candidate or provenance['generator_sha256']!=sha256(models.__file__)
                or source!={'src/'+k:v for k,v in bundle_hashes(project/'src').items()}
                or provenance['manifest_sha256']!=sha256(project/'plugin.json')
                or (project/'src/VoiceEngine.h').read_text()!=models.patch_model((models.SOURCE/'src/VoiceEngine.h').read_text(),candidate)):
            raise ValueError('Adaptive control source/provenance differs')
        retained=manifest['parent_records'][candidate['parent']]
        parent_path=driver.checked_file(retained['summary']);parent=study.read_json(parent_path);parent_root=parent_path.parent
        binary=driver.checked_file(retained['binary']);driver.checked_file(retained['build_provenance'])
        for p,h in retained['source_sha256'].items():driver.checked_file({'path':p,'sha256':h})
        for name,h in source.items():
            if sha256(parent_root/'project'/name)!=h:raise ValueError('Control is not exact R parent source')
        if sha256(project/'plugin.json')!=sha256(parent_root/'project/plugin.json'):
            raise ValueError('Exact control plugin manifest differs')
        if parent['definitions']!=[f'{k}={v}' for k,v in sorted(candidate['definitions'].items())]:
            raise ValueError('Exact control build definitions differ')
        original_driver=driver.ROOT/'evidence/formant-400/formant400-development-v1.py'
        prior_driver_digest=parent['tracked_sha256'][str(driver.ROOT/'comparison/formant400.py')]
        if sha256(original_driver)!=prior_driver_digest:
            raise ValueError('Original R driver snapshot does not match parent provenance')
        tracked.update({p:sha256(p) for p in (Path(args.manifest).resolve(),Path(models.__file__),Path(__file__),original_driver,
            project/'model-provenance.json',project/'plugin.json',parent_path,binary,Path(retained['build_provenance']['path']))})
        tracked.update({Path(p):h for p,h in retained['source_sha256'].items()})
        tracked.update({project/name:h for name,h in source.items()})
        previous={r['id']:r for r in parent['rows']};results={};case_checks=[]
        for suite in driver.SUITES:
            summary_path=driver.checked_file(retained['study_summaries'][suite]);tracked[summary_path]=sha256(summary_path)
            summary=study.read_json(summary_path);driver.validate_matrix(summary,suite)
            if (summary['candidate_sha256']!=retained['binary']['sha256']
                    or [r['sha256'] for r in summary['user_inputs']]!=[sha256(p) for p in inputs[suite]]):
                raise ValueError('Retained R study binary/input identity differs')
            results[suite]=summary
            for row in summary['rows']:
                identifier=suite+'/'+row['id'];saved=previous[identifier];case=summary_path.parent/row['path']
                identities={case/'candidate.wav':saved['audio_sha256']['candidate'],
                    case/'reference/output.wav':saved['audio_sha256']['reference'],
                    case/'candidate-manifest.json':saved['capture_manifest_sha256']['candidate'],
                    case/'reference/manifest.json':saved['capture_manifest_sha256']['reference']}
                for p,h in identities.items():driver.checked_file({'path':p,'sha256':h});tracked[p]=h
                # Re-read retained arrays through DSP Lab for finite/shape validation,
                # without normalization, rewriting, rendering, or new comparisons.
                a=study.read_float32_stereo(case/'candidate.wav',48000)
                b=study.read_float32_stereo(case/'reference/output.wav',48000)
                if a.shape!=b.shape:raise ValueError('Retained R capture lengths differ')
                case_checks.append({'id':identifier,'frames':len(a),'identities_verified':True})
        measured=driver.aggregate(results,comparators)
        for key in ('score_db','dR_db','dS_db'):
            if abs(measured[key]-parent[key])>1e-12:raise ValueError('Exact R control aggregate changed')
        for row in measured['rows']:
            saved=previous[row['id']]
            for view in driver.VIEWS:
                if row[view]!=saved[view]:raise ValueError('Exact R control per-row metrics changed')
            for key in ('audio_sha256','capture_manifest_sha256'):row[key]=saved[key]
            suite,identifier=row['id'].split('/',1);row['retained_case_root']=str(parent_root/'studies'/suite/identifier)
        if len(case_checks)!=154:raise ValueError('Incomplete retained R control matrix')
        for p,h in tracked.items():
            if sha256(p)!=h:raise ValueError('Retained control evidence changed: '+str(p))
        shutil.copytree(project/'src',output/'project/src');shutil.copy2(project/'plugin.json',output/'project/plugin.json')
        shutil.copy2(project/'model-provenance.json',output/'model-provenance.json');shutil.copy2(args.manifest,output/'manifest.json')
        linkage={'parent':candidate['parent'],'parent_summary':retained['summary'],
            'parent_build_provenance':retained['build_provenance'],'binary':retained['binary'],
            'source_sha256':retained['source_sha256'],'original_driver_snapshot':{'path':str(original_driver),'sha256':sha256(original_driver)},
            'case_checks':case_checks,'new_audio_renders':0,'new_native_builds':0,
            'meaning':'Exact source/definitions reuse of completed R recordings; not independent evidence or a new gain.'}
        report={**measured,'candidate':candidate,'definitions':parent['definitions'],'split':'development',
            'separate_control':True,'development_eligible':False,'status':'reused_exact_parent_control',
            'rate':48000,'block':128,'candidate_sha256':retained['binary']['sha256'],
            'retained_binary':str(binary),'source_sha256':{'project/'+k:v for k,v in source.items()},
            'generator_sha256':sha256(models.__file__),'manifest_sha256':sha256(args.manifest),
            'dsp_lab':toolchain(),'calibration':parent['calibration'],'catalog_sha256':sha256(args.catalog),
            'study_summary_sha256':parent['study_summary_sha256'],'study_roots':{s:str(parent_root/'studies'/s) for s in driver.SUITES},
            'parent_reuse':linkage,'tracked_sha256':{str(p):h for p,h in tracked.items()},
            'conclusion':'Reused exact R control. No new renders, independent improvement, fresh qualification, or sonic identity claim.'}
        write_json(output/'control-reuse.json',linkage);write_json(output/'summary.json',report)
        print(json.dumps({'candidate_id':candidate['candidate_id'],'reused_parent':candidate['parent'],
            'score_db':report['score_db'],'new_audio_renders':0,'summary':str(output/'summary.json')}),flush=True)
        return report
    except Exception as error:
        write_json(output/'failure.json',{'status':'failed','rankable':False,'candidate_id':candidate['candidate_id'],'error':str(error)})
        raise


def run(args):
    if not args.plan and args.output is not None and Path(args.output).exists():
        raise FileExistsError('Output directory already exists')
    _,_,candidate=models.load_candidate(args.manifest,args.candidate_id)
    if candidate['reuse_only']:return reuse_control(args)
    return driver.run(args,model_loader=models.load_candidate)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--candidate-id',required=True)
    parser.add_argument('--catalog',type=Path,default=driver.CATALOG)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--plan',action='store_true')
    args=parser.parse_args()
    try:run(args)
    except Exception as error:parser.exit(1,f'{type(error).__name__}: {error}\n')


if __name__=='__main__':main()
