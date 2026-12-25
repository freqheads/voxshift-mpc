"""Unchanged routing fixture plus reused actual-member/type/layout witness.
No duplicated native owner test run. ARM witness uses the same frozen source.
"""
from pathlib import Path
import json,subprocess
from dsp_lab.cpp import compare_programs,get_include
from dsp_lab.provenance import sha256,write_json
from twosum29_policy import OUT,bound,owners,ident

def main():
    binding,package=bound();receipt=OUT/'build29-full.json';record=json.loads(receipt.read_text())
    if record['schema']!='voxshift-twosum29-gated-build-v1' or record['status']!='built-no-timing' or record['dsp_lab']!=package or record['source_binding']!=ident(OUT/'source-binding29.json'):raise ValueError('Actual fresh29 matched SDK build required')
    for role,entry in record['projects'].items():
        if {p.name:sha256(p) for p in (Path(entry['path'])/'src').iterdir() if p.is_file()}!=binding['source_files'][role]:raise ValueError('Actual built14 source changed')
    output=OUT/'source-functional29-full.json'
    if output.exists():raise FileExistsError(output)
    sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
    flags=['-std=c++17','-O2','-Wall','-Wextra','-pedantic','-isystem',str(sdk/'usr/include/c++/v1'),'-DVOXSHIFT_REALTIME_TEST_ACCESS=1']
    source=OUT/'fixtures/rolling110_gate_probe.cpp'
    ref=Path(record['projects']['reference']['path'])/'src';cand=Path(record['projects']['candidate']['path'])/'src'
    result=compare_programs(source,[ref,get_include()],[cand,get_include()],flags=flags+['-D'+v for v in record['definitions']['reference']]+['-MD','-MF',str(OUT/'functional29-reference.d')],candidate_flags=flags+['-D'+v for v in record['definitions']['candidate']]+['-MD','-MF',str(OUT/'functional29-candidate.d')],timeout=240)
    for row in result['variants']:
        rows=[json.loads(line) for line in row['stderr'].splitlines()];row['functional']=rows[-1];row['static_cases']=rows[:-1]
        if row['functional'].get('passed') is not True:raise ValueError('Original routing fixture assertion failed')
    report={'schema':'voxshift-twosum29-routing-functional-v1','dsp_lab':package,'passed':True,'composition':'full','study':record['study'],'build_receipt':ident(receipt),'routing_probe':ident(source),'comparison':result,'supplemental_actual_member_witness_reused':owners(binding),
        'limits':'Routing assertions remain unchanged. New4 native actual member/type/layout/compiled2/separate/deferred/startup/zero C++ RT allocation comes from bound completed owner witness, not a repeat or invented fast-path count. Cross-output equality descriptive; fresh all20/60/12pitch/bridge/OWN/ARM/callback gates mandatory.'}
    write_json(output,report);print(output)
if __name__=='__main__':main()
