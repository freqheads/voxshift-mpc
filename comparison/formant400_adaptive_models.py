#!/usr/bin/env python3
"""Bounded predeclared S activation/advance/reset-phase DEVELOPMENT family.

All80 R outcomes are retained. Sources derive from exact P001 through the frozen
R generator, then only the declared S changes. No hosting or fresh reservation
access occurs in this module. The common F400 runner owns all native execution.
"""
import argparse
from itertools import product
import json
from pathlib import Path
import shutil
import sys

from dsp_lab.provenance import bundle_hashes,sha256,write_json
import formant400_models as original
from formant100_wet import replace_checked

ROOT=Path(__file__).resolve().parents[1]
SOURCE=original.SOURCE
PROTOCOL='f400-adaptive-activation-advance-reset-phase-v1'
ORIGINAL_GENERATOR_SHA='ba90c4f53f5c93e18f3095ae450ac13b57f741c8f77157d7c71dac43270c8bc3'
PARENTS=('R009','R008','R049','R069')
RESET_PARENT='R049'
ADVANCES=(0.,8.75,17.5)
ACTIVATIONS=('conservative','zero_extension')
PARENT_ROOT=Path('/private/tmp/voxshift-f400-candidates')
AMENDMENTS=(ROOT/'evidence/formant-400/AMENDMENT_ACTIVATION.md',
            ROOT/'evidence/formant-400/AMENDMENT_INITIAL_PHASE.md')


def declarations():
    """Thirty ordered S000–S029 configurations, of which four reuse exact R."""
    parents={r['candidate_id']:r for r in original.grid()}
    rows=[]
    for parent,advance,activation in product(PARENTS,ADVANCES,ACTIVATIONS):
        control=advance==8.75 and activation=='conservative'
        rows.append(dict(candidate_id=f'S{len(rows):03d}',track='S',parent=parent,
            parent_declaration=parents[parent],source_read_advance_samples=advance,
            activation=activation,initial_phase='parent',control=control,reuse_only=control,
            exact_anchor=parent if control else None,qualified_sample_rate=48000,
            definitions=dict(original.DEFINITIONS)))
    for advance,activation in product(ADVANCES,ACTIVATIONS):
        rows.append(dict(candidate_id=f'S{len(rows):03d}',track='S',parent=RESET_PARENT,
            parent_declaration=parents[RESET_PARENT],source_read_advance_samples=advance,
            activation=activation,initial_phase='reset_zero',control=False,reuse_only=False,
            exact_anchor=None,qualified_sample_rate=48000,definitions=dict(original.DEFINITIONS)))
    return rows


def grid():
    return [r for r in declarations() if not r['control']]


def controls():
    return [r for r in declarations() if r['control']]


def _replace_count(source,before,after,count):
    if source.count(before)!=count:
        raise ValueError('Unexpected parent source occurrence count: '+before)
    return source.replace(before,after)


def patch_model(parent_source,declaration):
    """Exact P001 -> frozen R -> declared advance/gating/reset-zero change."""
    row={k:v for k,v in declaration.items() if k!='project_dir'}
    if row not in declarations():raise ValueError('Expected exact predeclared S configuration')
    source=original.patch_model(parent_source,row['parent_declaration'])
    advance=row['source_read_advance_samples']
    if advance!=8.75:
        value=str(float(advance))
        source=_replace_count(source,'+8.75*std::min(1.f,std::fabs(formant_))',
                              '+'+value+'*std::min(1.f,std::fabs(formant_))',2)
        source=replace_checked(source,'*maximumPeriod+8.75f;',
                               '*maximumPeriod+'+value+'f;')
    if row['activation']=='zero_extension':
        # Activation policy only. historySample's exact individual read guard
        # and the global sourceBounded excursion/retention gate remain intact.
        source=replace_checked(source,'&&markCount_[ch]>=3&&grainAvailableNow[ch];',
                               '&&markCount_[ch]>=3;')
        source=replace_checked(source,'if(grainAvailableNow[ch]&&grainMix_[ch]>1.e-7f)wet+=',
                               'if(grainMix_[ch]>1.e-7f)wet+=')
    if row['initial_phase']=='reset_zero':
        start=source.index('        if(!f400Seeded_[ch]){')
        end=source.index('        // Frequency integration continues during unvoiced gaps;',start)
        source=source[:start]+'''        // S reset-zero: phase starts at reset, including preroll; never peak-seed.
'''+source[end:]
        source=replace_checked(source,'f400PreviousVoiced_.fill(false);f400Seeded_.fill(false);',
                               'f400PreviousVoiced_.fill(false);f400Seeded_.fill(true);')
    return source


def parent_record(identifier,parent_root=PARENT_ROOT):
    """Verify a completed R parent's actual source, binary and declaration link."""
    path=Path(parent_root)/identifier/'summary.json'
    data=json.loads(path.read_text());root=path.parent
    row=next(r for r in original.grid() if r['candidate_id']==identifier)
    if ({k:v for k,v in data['candidate'].items() if k!='project_dir'}!=row
            or data['status']!='measured_development' or not data['rankable']
            or data['case_count']!=154):
        raise ValueError('R parent summary/declaration differs')
    sources={}
    for rel,digest in data['source_sha256'].items():
        source=root/rel
        if sha256(source)!=digest:raise ValueError('R parent source changed: '+str(source))
        sources[str(source.resolve())]=digest
    build_path=root/'build.json';build=json.loads(build_path.read_text())
    if sha256(build_path)!=data['build_provenance_sha256']:
        raise ValueError('R parent build record changed')
    binary=Path(build['binary'])
    if (sha256(binary)!=data['candidate_sha256'] or build['binary_sha256']!=data['candidate_sha256']
            or build['definitions']!=data['definitions']):
        raise ValueError('R parent binary/build linkage changed')
    expected=original.patch_model((SOURCE/'src/VoiceEngine.h').read_text(),row)
    if (root/'project/src/VoiceEngine.h').read_text()!=expected:
        raise ValueError('R parent is not exact frozen transformation')
    return {'summary':{'path':str(path.resolve()),'sha256':sha256(path)},
        'build_provenance':{'path':str(build_path.resolve()),'sha256':sha256(build_path)},
        'binary':{'path':str(binary.resolve()),'sha256':sha256(binary)},
        'source_sha256':sources,'definitions':data['definitions'],
        'study_summaries':{s:{'path':str(root/'studies'/s/'summary.json'),'sha256':h}
                           for s,h in data['study_summary_sha256'].items()}}


def generate(output,parent_root=PARENT_ROOT):
    """Create30 projects in a fresh directory; four are reuse-only controls."""
    if sha256(original.__file__)!=ORIGINAL_GENERATOR_SHA:
        raise ValueError('Frozen R generator changed')
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    parents={name:parent_record(name,parent_root) for name in PARENTS}
    source=(SOURCE/'src/VoiceEngine.h').read_text();before=bundle_hashes(SOURCE/'src')
    rows=declarations()
    for row in rows:
        project=output/row['candidate_id'];shutil.copytree(SOURCE,project)
        (project/'src/VoiceEngine.h').write_text(patch_model(source,row));row['project_dir']=str(project)
        actual={'src/'+k:v for k,v in bundle_hashes(project/'src').items()}
        if row['control']:
            retained={str(Path(p).relative_to(Path(parents[row['parent']]['summary']['path']).parent/'project')):h
                      for p,h in parents[row['parent']]['source_sha256'].items() if Path(p).parent.name=='src'}
            if actual!=retained:raise ValueError('Exact S parent control changed source')
        write_json(project/'model-provenance.json',{'declaration':row,'protocol':PROTOCOL,
            'generator_sha256':sha256(__file__),'original_generator_sha256':ORIGINAL_GENERATOR_SHA,
            'source_sha256':actual,'manifest_sha256':sha256(project/'plugin.json'),
            'parent_record':parents[row['parent']],
            'amendments':[{'path':str(p),'sha256':sha256(p)} for p in AMENDMENTS],
            'source_law':'q=m+r*(t-m)+(r-1)*T_m+A*min(1,abs(smoothed F))',
            'bound':'E=abs(r-1)*(1+1/r)*(sr/65)+abs(A); E+3<N and N+E+3<History; all individual cubic guards unchanged',
            'zero_extension':'Only activation/blend availability gates removed; unavailable individual reads still contribute zero after exact causal/stale rejection.',
            'reset_zero':'Only R049 resetzero variants: phase0/default220Hz at reset, integrate first sample/preroll/unvoiced gaps, no first-peak seed; emit effectively voiced crossings only.',
            'selection_data':'Explicit bounded adaptive DEVELOPMENT amendment; all80R retained; no F400 reservation access.',
            'reuse_control':row['control'],'limits':'No identified vendor mechanism or sonic/listening/hardware qualification.'})
    if before!=bundle_hashes(SOURCE/'src'):raise ValueError('P001 source changed')
    manifest={'protocol':PROTOCOL,'generator_sha256':sha256(__file__),
        'original_generator_sha256':ORIGINAL_GENERATOR_SHA,'parent_records':parents,
        'amendments':[{'path':str(p),'sha256':sha256(p)} for p in AMENDMENTS],
        'candidates':[r for r in rows if not r['control']],
        'separate_controls':[r for r in rows if r['control']]}
    write_json(output/'candidates.json',manifest);return manifest


def load_candidate(path,identifier):
    """Explicit family loader for common F400 runner; source controls stay reuse-only."""
    path=Path(path);manifest=json.loads(path.read_text())
    if (manifest['protocol']!=PROTOCOL or manifest['generator_sha256']!=sha256(__file__)
            or manifest['original_generator_sha256']!=ORIGINAL_GENERATOR_SHA
            or sha256(original.__file__)!=ORIGINAL_GENERATOR_SHA):
        raise ValueError('Adaptive generator/frozen R identity differs')
    for key,expected in [('candidates',grid()),('separate_controls',controls())]:
        if [{k:v for k,v in r.items() if k!='project_dir'} for r in manifest[key]]!=expected:
            raise ValueError('S model declarations differ')
    if set(manifest['parent_records'])!=set(PARENTS):
        raise ValueError('All four selected R-parent identities are required')
    if manifest['amendments']!=[{'path':str(p),'sha256':sha256(p)} for p in AMENDMENTS]:
        raise ValueError('Adaptive amendment identities differ')
    for record in manifest['amendments']:
        if sha256(record['path'])!=record['sha256']:raise ValueError('Pre-S amendment changed')
    for name,record in manifest['parent_records'].items():
        current=parent_record(name,Path(record['summary']['path']).parent.parent)
        if current!=record:raise ValueError('Frozen R parent identities changed')
    found=[r for r in [*manifest['candidates'],*manifest['separate_controls']] if r['candidate_id']==identifier]
    if len(found)!=1:raise ValueError('Unknown S model')
    model=json.loads((Path(found[0]['project_dir'])/'model-provenance.json').read_text())
    if (model['parent_record']!=manifest['parent_records'][found[0]['parent']]
            or model['amendments']!=manifest['amendments']
            or model['original_generator_sha256']!=ORIGINAL_GENERATOR_SHA):
        raise ValueError('Adaptive source parent/amendment provenance differs')
    return sys.modules[__name__],manifest,found[0]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--parent-root',type=Path,default=PARENT_ROOT)
    args=parser.parse_args();generate(args.output,args.parent_root)
