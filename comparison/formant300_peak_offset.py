#!/usr/bin/env python3
"""Four adaptive-development controls isolating fixed advance in the incumbent.

All D/E outcomes remain retained; same endpoint and no reserved input access.
"""
import argparse
from pathlib import Path
import json
import shutil
from dsp_lab.provenance import sha256,write_json,bundle_hashes
import formant300_models as base

PROTOCOL='f300-peak-offset-adaptive-development-v1'
ADVANCES=(0.,8.75,17.5,26.25)
AMENDMENT=('Second explicit adaptive DEVELOPMENT amendment: isolate the measured '
    'fixed-sample advance in the unchanged peak-clock B088 architecture. All80 D '
    'and16 E declarations/results retained; no endpoint changes/private access.')
SOURCE=Path('/private/tmp/voxshift-f300-comparators/B088/project')


def grid():
    return [{'candidate_id':f'P{i:03d}','track':'P','parent':'B088',
        'advance_samples':a,'read_law':'incumbent-period-read-plus-fixed-advance',
        'qualified_sample_rate':48000,'exact_anchor':'B088' if a==0 else None,
        'definitions':{'VOXSHIFT_EXPERIMENTAL_FORMANT':2,'F100_EPOCH':0,
            'F100_TAPER':2,'F100_SUPPORT':0,'F100_INTERPOLATION':1}}
        for i,a in enumerate(ADVANCES)]


def patch(source,advance):
    if advance not in ADVANCES:raise ValueError('Undeclared advance')
    if advance==0:return source
    source=base.wet.replace_checked(source,
        'sum+=w*historySample(ch,mark.at+ratio*distance+1.0f*(ratio-1)*mark.period);',
        f'sum+=w*historySample(ch,mark.at+ratio*distance+1.0f*(ratio-1)*mark.period+{advance:.17g}*std::min(1.f,std::fabs(formant_)));')
    return base.wet.replace_checked(source,
        'const float required=std::max(support+1.3f,std::fabs(ratio-1)*(1.f+support))*periodBound+2.f;',
        f'const float required=std::max(support+1.3f,std::fabs(ratio-1)*(1.f+support))*periodBound+2.f+{advance:.2f}f;')


def generate(output,source=SOURCE):
    source=Path(source).resolve(strict=True);before=bundle_hashes(source/'src')
    historical=json.loads((base.wet.ROOT/'evidence/formant-100/finalists-frozen.json').read_text())
    expected={Path(p).name:h for c in historical['candidates'] if c['candidate_id']=='B088' for p,h in c['source_sha256'].items()}
    if before!=expected:raise ValueError('Incumbent source is not exact B088')
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False);rows=grid()
    for row in rows:
        project=output/row['candidate_id'];project.mkdir()
        shutil.copytree(source/'src',project/'src');shutil.copy2(source/'plugin.json',project/'plugin.json')
        engine=project/'src/VoiceEngine.h';engine.write_text(patch(engine.read_text(),row['advance_samples']))
        row['project_dir']=str(project)
        write_json(project/'model-provenance.json',{'declaration':row,
            'source_sha256':{'src/'+k:v for k,v in bundle_hashes(project/'src').items()},
            'manifest_sha256':sha256(project/'plugin.json'),'generator_sha256':sha256(__file__),
            'base_generator_sha256':sha256(base.__file__),'incumbent_source_sha256':before,
            'equation':'q=m+r*(t-m)+(r-1)*Tm+A*min(1,abs(smoothed F)/1semitone)',
            'adaptive_development_amendment':AMENDMENT,
            'safety':'Inherited B088 tracker-period guard plus abs(A); exact cubic causal/stale-read rejection retained. Inherited tracker-period bounding limitations remain, not a new worst-stored-period guarantee.',
            'limits':'Fixed global DSP parameter, no per-case alignment. Nearzero ramp is engineering regularization; no unique vendor mechanism/sonic identity claim.'})
    if before!=bundle_hashes(source/'src'):raise ValueError('Incumbent source changed')
    manifest={'protocol':PROTOCOL,'candidates':rows,'adaptive_development_amendment':AMENDMENT,
        'generator_sha256':sha256(__file__),'base_generator_sha256':sha256(base.__file__)}
    write_json(output/'candidates.json',manifest);return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();generate(args.output)
