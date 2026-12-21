#!/usr/bin/env python3
"""Frozen F200 validation policy; licensed capture is a separate authorized step.

DSP Lab and formant_study own hosting, archive verification and measurements.
This module owns VoxShift matrix, comparator, grouping and engineering policy.
It must only be run after source/binary finalist freeze. See FORMANT200_API.md.
"""
import argparse
from collections import Counter
from functools import cmp_to_key
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json
import formant_study as study
from formant100 import finite_tree
from run import reference_controls

FORMANTS = (-12., -6., -3., 0., 3., 6., 12.)
METRICS = ('residual_rms_dbfs', 'spectral_magnitude_rmse_db')
VIEWS = ('raw', 'fixed_delay')
MAX_REGRESSION_DB = 1.0


def checked_file(entry):
    """Resolve one explicit path/SHA-256 identity; mismatch raises ValueError."""
    path = Path(entry['path']).resolve(strict=True)
    if sha256(path) != entry['sha256']:
        raise ValueError('Frozen file hash mismatch: '+str(path))
    return path


def matrix(summary, labels):
    """Require all eight probes/seven physical formants at 48 kHz/block128."""
    if Counter(labels.values()) != {'natural':6, 'synthetic':2}:
        raise ValueError('Declare six natural and two synthetic probes')
    expected = {p+'/'+study.case_name(f) for p in labels for f in FORMANTS}
    rows = summary['rows']
    if (summary['rate'], summary['block']) != (48000,128):
        raise ValueError('Validation requires 48000 Hz / block128')
    if len(rows)!=56 or {r['id'] for r in rows}!=expected:
        raise ValueError('Expected exact 56-case validation matrix')
    if not finite_tree(rows):
        raise ValueError('Nonfinite scalar evidence')
    for row in rows:
        probe=row['id'].split('/')[0]
        if row['id']!=probe+'/'+study.case_name(row['settings']['Formant']):
            raise ValueError('Case ID and physical formant differ: '+row['id'])
        if row['reference_settings']!=reference_controls(study.controls(row['settings']['Formant'])):
            raise ValueError('Reference readback policy differs: '+row['id'])
        if row['settings'] != study.controls(row['settings']['Formant']):
            raise ValueError('Isolated control policy differs: '+row['id'])
        for view in VIEWS:
            if any(not math.isfinite(row[view][m]) for m in METRICS):
                raise ValueError('Nonfinite core metric: '+row['id'])
    return {r['id']:r for r in rows}


def group(rows, view, comparator):
    """Equal-case scalar summaries; callers select class and direction first."""
    if not rows:
        raise ValueError('Empty declared result group')
    deltas = lambda row: row['delta'][view][comparator]
    values = {m:[deltas(row)[m] for row in rows] for m in METRICS}
    means = {m:sum(v)/len(v) for m,v in values.items()}
    medians = {}
    for metric, items in values.items():
        items=sorted(items);mid=len(items)//2
        medians[metric]=(items[mid]+items[~mid])/2
    return {'case_count':len(rows), 'mean_change_db':means,
        'mixed_mean_db':sum(means.values())/2, 'median_change_db':medians,
        'worst':{m:max(({'id':r['id'],'change_db':deltas(r)[m]} for r in rows),
                       key=lambda item:item['change_db']) for m in METRICS},
        'regression_count':{m:sum(v>0 for v in items) for m,items in values.items()},
        'improvement_count':{m:sum(v<0 for v in items) for m,items in values.items()}}


def assess(candidate, comparators, labels):
    """Compare frozen audio metrics to original and B088; lower deltas improve.

    Inputs are completed formant_study summary dictionaries. The result retains
    every absolute row and raw/fixed delta, shifted class/direction/voice means,
    neutral groups and the predeclared engineering eligibility assessment.
    No normalization, fitting, ranking/reselection or listening inference occurs.
    """
    if set(comparators) != {'original','B088'}:
        raise ValueError('Both original and B088 comparators are required')
    current=matrix(candidate,labels)
    old={name:matrix(summary,labels) for name,summary in comparators.items()}
    rows=[]
    for identifier, row in sorted(current.items()):
        probe=identifier.split('/')[0]
        item={'id':identifier,'probe':probe,'class':labels[probe],
              'formant':row['settings']['Formant'],'split':'fresh_validation',
              'candidate':row,'comparators':{},'delta':{view:{} for view in VIEWS}}
        for name, baseline in old.items():
            previous=baseline[identifier]
            if (row['settings']!=previous['settings'] or
                    row['reference_settings']!=previous['reference_settings']):
                raise ValueError('Comparator controls differ: '+identifier)
            item['comparators'][name]=previous
            for view in VIEWS:
                item['delta'][view][name]={m:row[view][m]-previous[view][m] for m in METRICS}
        rows.append(item)
    aggregate={}
    for view in VIEWS:
        aggregate[view]={}
        for name in comparators:
            groups={}
            for kind in ('natural','synthetic'):
                members=[r for r in rows if r['class']==kind]
                groups[kind]={
                    'shifted':group([r for r in members if r['formant']!=0],view,name),
                    'neutral':group([r for r in members if r['formant']==0],view,name),
                    'negative':group([r for r in members if r['formant']<0],view,name),
                    'positive':group([r for r in members if r['formant']>0],view,name),
                    'per_probe_shifted':{probe:group([r for r in members if r['probe']==probe and r['formant']!=0],view,name)
                                         for probe in labels if labels[probe]==kind}}
            aggregate[view][name]=groups
    eligibility={}
    for name in comparators:
        primary=aggregate['fixed_delay'][name]['natural']['shifted']
        components=all(v<0 for v in primary['mean_change_db'].values())
        bounded=all(v['change_db']<=MAX_REGRESSION_DB for v in primary['worst'].values())
        eligibility[name]={'both_primary_components_improve':components,
            'all_natural_shifted_regressions_at_most_1db':bounded,'meets_engineering_criteria':components and bounded}
    return {'case_count':56,'all_core_metrics_finite':True,'aggregate':aggregate,
        'engineering_assessment':{'criteria':'Both shifted-natural component means <0 and every shifted-natural component regression <=+1.0 dB against BOTH comparators. Predeclared research criterion, not a perceptual/release threshold.',
            'comparators':eligibility,'meets_criteria':all(v['meets_engineering_criteria'] for v in eligibility.values())},
        'rows':rows,'conclusion':'Frozen reference-fidelity measurements; no listening-equivalence or hardware qualification verdict.'}



def policy():
    """Machine-readable policy sealed alongside the human protocol and adapter."""
    return {'rate':48000,'block':128,'formants':list(FORMANTS),
        'class_counts':{'natural':6,'synthetic':2},'metrics':list(METRICS),
        'primary':'equal natural voices and six nonzero formants, fixed_delay',
        'comparators':['original','B088'],'max_regression_db':MAX_REGRESSION_DB,
        'both_component_means_must_improve':True,'tie_epsilon_db':1e-9}


def execution_labels(manifest,reserved):
    """Bind ordered execution inputs/classes to the sealed prepared manifest."""
    entries=reserved['inputs'];probes=manifest['probes'];inputs=manifest['inputs']
    if (reserved['input_count']!=8 or len(entries)!=8 or len(probes)!=8 or len(inputs)!=8
            or reserved['sample_rate_hz']!=48000 or reserved['dtype']!='float32'
            or reserved['channels']!=2):
        raise ValueError('Reserved input schema/format differs')
    if len({e['id'] for e in entries})!=8:
        raise ValueError('Reserved source IDs must be unique')
    labels={}
    for i,(probe,entry,identity) in enumerate(zip(probes,entries,inputs)):
        kind=entry['kind']
        label='natural' if kind=='dry_vocal' else 'synthetic' if kind.startswith('synthetic_') else None
        if (probe['id']!=f'user-{i:02}' or probe['prepared_id']!=entry['id'] or probe['class']!=label
                or identity!={'path':entry['prepared_path'],'sha256':entry['prepared_sha256']}
                or entry['prepared_frames']<1):
            raise ValueError('Execution inputs/probes differ from sealed reserved manifest')
        labels[probe['id']]=label
    if Counter(labels.values())!={'natural':6,'synthetic':2}:
        raise ValueError('Reserved classes differ')
    return labels


def assessment_order(candidates):
    """Descriptive eligible order; never replace frozen candidates after results."""
    eligible=[c for c in candidates if c['engineering_assessment']['meets_criteria']]
    def keys(c):
        group=c['aggregate']['fixed_delay']['B088']
        natural=group['natural']['shifted']
        return (natural['mixed_mean_db'],max(v['change_db'] for v in natural['worst'].values()),
                group['synthetic']['shifted']['mixed_mean_db'],c['id'])
    def compare(a,b):
        x,y=keys(a),keys(b)
        for index,(left,right) in enumerate(zip(x,y)):
            if index==0 and abs(left-right)<=1e-9:continue
            if left!=right:return -1 if left<right else 1
        return 0
    return {'eligible_order':[c['id'] for c in sorted(eligible,key=cmp_to_key(compare))],
        'research_incumbent_retained':not eligible,'incumbent':'B088',
        'meaning':'Descriptive predeclared engineering assessment, no post-validation reselection or release approval.'}


def execute(args):
    manifest=study.read_json(args.manifest)
    sealed=checked_file(manifest['frozen_root'])
    frozen=study.read_json(sealed)
    if frozen.get('status')!='frozen_before_fresh_validation':
        raise ValueError('Source/binary freeze must precede validation')
    protocol=checked_file(frozen['validation_protocol'])
    if manifest.get('validation_protocol_sha256')!=sha256(protocol):
        raise ValueError('Validation protocol differs from freeze')
    adapter=checked_file(frozen['validation_adapter'])
    if adapter!=Path(__file__).resolve() or frozen['validation_policy']!=policy():
        raise ValueError('Sealed adapter/policy differs from executing code')
    private_path=checked_file({'path':frozen['private_manifest_path'],'sha256':frozen['private_manifest_sha256']})
    reserved=study.read_json(private_path)
    labels=execution_labels(manifest,reserved)
    if manifest.get('private_manifest_sha256')!=frozen['private_manifest_sha256']:
        raise ValueError('Reserved input identity differs from freeze')
    candidates=manifest['candidates']
    if not 1<=len(candidates)<=3 or len({c['id'] for c in candidates})!=len(candidates):
        raise ValueError('Require one to three unique frozen finalists')
    frozen_candidates={c['candidate_id']:c for c in frozen['candidates']}
    if set(frozen_candidates)!={c['id'] for c in candidates}:
        raise ValueError('Execution candidates differ from sealed selection')
    for c in candidates:
        if Path(c['id']).name!=c['id'] or c['id'] in ('.','..'):
            raise ValueError('Candidate ID must be a basename')
        original=frozen_candidates[c['id']]
        if (c['binary']['path']!=original['binary'] or c['binary']['sha256']!=original['binary_sha256']
                or {s['path']:s['sha256'] for s in c['sources']}!=original['source_sha256']
                or c['defines']!=original['definitions']):
            raise ValueError('Execution identities differ from freeze: '+c['id'])
        for entry in [c['binary'],*c['sources']]:checked_file(entry)
    inputs=[checked_file(entry) for entry in manifest['inputs']]
    if len(inputs)!=8 or list(labels)!=[f'user-{i:02}' for i in range(8)]:
        raise ValueError('Exactly eight ordered input/probe identities required')
    if set(manifest['comparators'])!={'original','B088'}:
        raise ValueError('Two exact comparator summaries required')
    baseline_paths={name:checked_file(entry) for name,entry in manifest['comparators'].items()}
    comparators={name:study.read_json(path) for name,path in baseline_paths.items()}
    for name,summary in comparators.items():
        matrix(summary,labels)
        if summary['candidate_sha256']!=frozen['comparators'][name]['binary_sha256']:
            raise ValueError('Comparator binary differs from freeze: '+name)
        if [e['sha256'] for e in summary['user_inputs']] != [e['sha256'] for e in manifest['inputs']]:
            raise ValueError('Comparator input hashes differ')
    destination=args.output_root.resolve()
    if destination.exists() or args.report.exists():raise FileExistsError('Output root or report already exists')
    protected=[{'path':str(args.manifest.resolve()),'sha256':sha256(args.manifest)},manifest['frozen_root'],
        frozen['validation_protocol'],frozen['validation_adapter'],
        {'path':str(private_path),'sha256':frozen['private_manifest_sha256']},
        *manifest['comparators'].values()]
    destination.mkdir(parents=True,exist_ok=False);args._owned_root=True
    identity={'manifest_sha256':sha256(args.manifest),'frozen_root_sha256':sha256(sealed),
        'adapter_sha256':sha256(__file__),'created_utc':datetime.now(timezone.utc).isoformat()}
    report={'status':'fresh_validation','completed':False,'identity':identity,'classes':labels,'candidates':[]}
    write_json(destination/'started.json',identity)
    write_json(args.report,report)
    for c in candidates:
        output=destination/c['id']
        summary=study.run(SimpleNamespace(rate=48000,block=128,formants=study.FORMANTS,
            input=inputs,probes=','.join(labels),split='all',plan=False,
            candidate=checked_file(c['binary']),reference=Path(manifest['reference_path']),
            reuse_reference=baseline_paths['original'].parent,output=output,
            candidate_source=[checked_file(e) for e in c['sources']],candidate_define=c['defines']))
        summary.update(split='fresh_validation',split_membership={p:'fresh_validation' for p in labels},
                       actual_input_classes=labels,frozen_validation=identity)
        for row in summary['rows']:
            row.update(split='fresh_validation',actual_input_class=labels[row['id'].split('/')[0]])
            write_json(output/row['path']/'comparison.json',row)
        write_json(output/'summary.json',summary)
        run=study.read_json(output/'run.json')
        run.update(split='fresh_validation',split_membership=summary['split_membership'],
                   actual_input_classes=labels,frozen_validation=identity)
        write_json(output/'run.json',run)
        study.listening_page(output,summary['rows'])
        result=assess(summary,comparators,labels)
        for entry in [c['binary'],*c['sources'],*manifest['inputs'],*protected]:checked_file(entry)
        report['candidates'].append({'id':c['id'],'output':str(output),
            'binary_sha256':c['binary']['sha256'],'calibration':summary['calibration'],**result})
        write_json(args.report,report)
    report['completed']=True;report['descriptive_assessment_order']=assessment_order(report['candidates']);write_json(args.report,report)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output-root',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    try:
        execute(args)
    except Exception as error:
        if getattr(args,'_owned_root',False):
            write_json(args.output_root/'failure.json',{'status':'failed','completed':False,'error':str(error)})
        raise


if __name__=='__main__':main()
