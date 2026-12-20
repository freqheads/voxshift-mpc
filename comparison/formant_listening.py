#!/usr/bin/env python3
"""Select verified isolated-formant captures for DSP Lab's local blind ABX page.

The adapter owns VoxShift controls and split/case selection; DSP Lab owns
randomization, opaque stimulus copies, page creation and the private key.
"""
import argparse
import json
from pathlib import Path

from dsp_lab.listening import prepare_abx
from dsp_lab.provenance import sha256

from formant_study import controls
from run import reference_controls


def _inside(root, path):
    path=path.resolve(strict=True)
    if root not in path.parents:raise ValueError('Capture path leaves its source run')
    return path


def prepare(args):
    root=args.run.resolve(strict=True)
    summary_path=root/'summary.json'
    summary=json.loads(summary_path.read_text())
    if summary.get('status')!='measured':raise ValueError('Expected a completed comparison run')
    rows=summary['rows']
    if args.case:
        if len(set(args.case))!=len(args.case):raise ValueError('Case ids must be distinct')
        wanted=set(args.case);rows=[r for r in rows if r['id'] in wanted]
        if len(rows)!=len(wanted):raise ValueError('Requested cases are missing or ambiguous')
    else:
        rows=[r for r in rows if args.split=='all' or r.get('split')==args.split]
    if not rows:raise ValueError('No cases selected; use the intended split or explicit --case')
    pairs=[];provenance=[]
    for row in rows:
        expected=controls(row['settings']['Formant'])
        if row['settings']!=expected:raise ValueError('Case is not isolated formant: '+row['id'])
        directory=_inside(root,root/row['path'])
        candidate_manifest=_inside(root,directory/'candidate-manifest.json')
        reference_manifest=_inside(root,directory/'reference/manifest.json')
        candidate=json.loads(candidate_manifest.read_text());reference=json.loads(reference_manifest.read_text())
        if candidate['settings']!=expected or reference['settings']!=reference_controls(expected):
            raise ValueError('Capture controls differ from selected case')
        for manifest in (candidate,reference):
            if (manifest['sample_rate']!=summary['rate'] or manifest['block_size']!=summary['block']
                    or manifest.get('normalization')!='none' or manifest.get('host_latency_compensation') is not False):
                raise ValueError('Capture timing/level policy differs from source summary')
        input_path=_inside(root,root/'inputs'/(row['id'].split('/')[0]+'.wav'))
        input_hash=sha256(input_path)
        if candidate['input_sha256']!=input_hash or reference['input_sha256']!=input_hash:
            raise ValueError('Input identity differs from the capture manifest')
        first=_inside(root,directory/'reference/output.wav');second=_inside(root,directory/'candidate.wav')
        pairs.append({'id':row['id'],'label':row['id'],'first':first,'second':second,
                      'first_sha256':reference['output_sha256'],'second_sha256':candidate['output_sha256']})
        provenance.append({'id':row['id'],'input_sha256':input_hash,
            'reference_manifest_sha256':sha256(reference_manifest),
            'candidate_manifest_sha256':sha256(candidate_manifest),'split':row.get('split','unspecified')})
    result=prepare_abx(pairs,args.output,answer_key=args.answer_key,seed=args.seed,
        trials_per_pair=args.trials_per_pair,metadata={'source_run':str(root),
        'source_summary_sha256':sha256(summary_path),'selected_cases':provenance,
        'objective':'isolated-formant discrimination using unchanged full captures; no sonic-identity verdict'})
    print(json.dumps(result,indent=2))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path,help='immutable completed formant_study comparison directory')
    parser.add_argument('--output',type=Path,required=True,help='new local public session directory')
    parser.add_argument('--answer-key',type=Path,required=True,help='new private JSON path OUTSIDE the session directory')
    parser.add_argument('--seed',type=int,required=True,help='explicit randomization seed; keep private from listener')
    parser.add_argument('--trials-per-pair',type=int,default=4,help='positive multiple of four for joint A/B/X balance')
    parser.add_argument('--split',choices=('development','heldout','all'),default='heldout')
    parser.add_argument('--case',action='append',help='exact case id; repeat to override split selection explicitly')
    prepare(parser.parse_args())


if __name__=='__main__':main()
