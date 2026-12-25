"""Run the unchanged actual-engine routing fixture for one startup27 composition.

Root executes this after the matching fresh build. No numerical/response gate is
relaxed; complete cross equality remains separately reported.
"""
from pathlib import Path
import argparse
import json
import subprocess
from dsp_lab.cpp import compare_programs,get_include
from dsp_lab.provenance import sha256,toolchain,write_json

PIN='000e7576c145216fbe9337f85f4b565112726754'
ROOT=Path('/private/tmp/voxshift-rolling-startup')
OUT=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--composition',choices=('full',),default='full');args=p.parse_args()
    package=toolchain();assert not PIN.startswith('PENDING_') and package['source_commit']==PIN and not package.get('editable_install')
    receipt=OUT/('build27-'+args.composition+'.json');record=json.loads(receipt.read_text())
    assert record['status']=='built-no-timing' and record['composition']==args.composition and record['dsp_lab']==package
    for label,entry in record['projects'].items():
        source_dir=Path(entry['path'])/'src'
        assert {q.name:sha256(q) for q in source_dir.iterdir() if q.is_file()}==entry['source_headers']
    output=OUT/('source-functional27-'+args.composition+'.json');assert not output.exists()
    sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
    flags=['-std=c++17','-O2','-Wall','-Wextra','-pedantic','-isystem',str(sdk/'usr/include/c++/v1'),'-DVOXSHIFT_REALTIME_TEST_ACCESS=1']
    source=ROOT/'tests/rolling110_gate_probe.cpp'
    ref=Path(record['projects']['reference']['path'])/'src';cand=Path(record['projects']['candidate']['path'])/'src'
    result=compare_programs(source,[ref,get_include()],[cand,get_include()],
        flags=flags+['-D'+value for value in record['definitions']['reference']]+['-MD','-MF',str(OUT/('functional27-'+args.composition+'-reference.d'))],
        candidate_flags=flags+['-D'+value for value in record['definitions']['candidate']]+['-MD','-MF',str(OUT/('functional27-'+args.composition+'-candidate.d'))],timeout=240)
    for row in result['variants']:
        rows=[json.loads(line) for line in row['stderr'].splitlines()];row['functional']=rows[-1];row['static_cases']=rows[:-1]
    report={'schema':'voxshift-startup27-confirmed110-functional-v1','dsp_lab':package,'composition':args.composition,'kind':record['kind'],
        'build_receipt':{'path':str(receipt),'sha256':sha256(receipt)},'probe':{'path':str(source),'sha256':sha256(source)},
        'objective':'Unchanged actual-engine confirmed110 route, zeroqueue/fullband fallback, release, lifecycle and downstream controls.',
        'limits':'Complete cross-output equality descriptive; fresh all20 numerical/quiet-HF/applicable harmonic SDK gates remain mandatory. No timing, hostedMPC, listening or default admission.',
        'passed':all(row['functional']['passed'] for row in result['variants']),'comparison':result}
    write_json(output,report);print(json.dumps({'passed':report['passed'],'exact_complete_cross_output':result['equal'],'report':str(output)}));assert report['passed']


if __name__=='__main__':main()
