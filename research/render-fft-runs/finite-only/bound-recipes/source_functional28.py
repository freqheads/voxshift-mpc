"""Future actual-engine routing plus shared-plan usage/fallback/allocation checks.
The original routing fixture stays intact; the smaller witness is additional.
"""
from pathlib import Path
import argparse,json,subprocess
from dsp_lab.cpp import compare_programs,get_include
from dsp_lab.provenance import sha256,write_json
from study28_policy import PIN,OUT,STUDY,bound

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--composition',choices=('full',),default='full');p.parse_args()
    binding,package=bound();receipt=OUT/'build28-full.json';record=json.loads(receipt.read_text())
    assert record['schema']=='voxshift-render-fft28-gated-build-v1' and record['status']=='built-no-timing' and record['study']==STUDY and record['dsp_lab']==package
    assert record['source_binding']=={'path':str(OUT/'source-binding28.json'),'sha256':sha256(OUT/'source-binding28.json')}
    for label,entry in record['projects'].items():
        assert {p.name:sha256(p) for p in (Path(entry['path'])/'src').iterdir() if p.is_file()}==binding['source_files'][label]
    output=OUT/'source-functional28-full.json';assert not output.exists()
    sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
    flags=['-std=c++17','-O2','-Wall','-Wextra','-pedantic','-isystem',str(sdk/'usr/include/c++/v1'),'-DVOXSHIFT_REALTIME_TEST_ACCESS=1']
    results={}
    for fixture in ('rolling110_gate_probe.cpp','render_fft_policy_probe.cpp'):
        source=OUT/'fixtures'/fixture
        assert sha256(source)==binding['fixtures'][fixture]['sha256']
        # Keep routing's original17 reference. Usage witness needs current source
        # with both new opt-ins off to expose the same original lifecycle API.
        ref=Path(record['projects']['reference']['path'])/'src';cand=Path(record['projects']['candidate']['path'])/'src'
        refdefs=record['definitions']['reference']
        if fixture=='render_fft_policy_probe.cpp':
            ref=cand;refdefs=[value for value in record['definitions']['candidate'] if not value.startswith(('VOXSHIFT_RESEARCH_FINITE_RENDER_FFT=','VOXSHIFT_RESEARCH_RENDER_FFT_BANK='))]+['VOXSHIFT_RESEARCH_FINITE_RENDER_FFT=0','VOXSHIFT_RESEARCH_RENDER_FFT_BANK=0']
        result=compare_programs(source,[ref,get_include()],[cand,get_include()],flags=flags+['-D'+v for v in refdefs]+['-MD','-MF',str(OUT/('functional28-'+fixture+'-reference.d'))],candidate_flags=flags+['-D'+v for v in record['definitions']['candidate']]+['-MD','-MF',str(OUT/('functional28-'+fixture+'-candidate.d'))],timeout=240)
        for row in result['variants']:
            rows=[json.loads(line) for line in row['stderr'].splitlines()];row['functional']=rows[-1];row['static_cases']=rows[:-1]
            assert row['functional']['passed']
        results[fixture]=result
    candidate=results['render_fft_policy_probe.cpp']['variants'][1]['functional']
    assert candidate['finite_feature']==(STUDY=='finite_only') and candidate['bank_feature']==(STUDY=='bank_only')
    if STUDY=='finite_only':
        assert candidate['engine_adaptive_plan']['finiteRuns']>0 and candidate['engine_adaptive_plan']['rejectedCalls']==0
        assert candidate['direct_policy_fallback_plan']['fallbackRuns']==1 and candidate['direct_policy_fallback_plan']['rejectedCalls']==0
    else:
        assert len(candidate['engine_bank']['runsBySize'])==8 and sum(candidate['engine_bank']['runsBySize'])>0 and candidate['engine_bank']['rejectedCalls']==0
        assert candidate['direct_bank']['runsBySize']==[1,0,0,0,0,0,0,0] and candidate['direct_bank']['rejectedCalls']==0
    assert all(candidate[key]==0 for key in ('tick_allocations','tick_frees','reset_allocations','reset_frees'))
    report={'schema':'voxshift-render-fft28-routing-usage-functional-v1','dsp_lab':package,'study':STUDY,'composition':'full','build_receipt':{'path':str(receipt),'sha256':sha256(receipt)},'passed':True,'comparison':results,
        'limits':'Cross-candidate equality descriptive; unchanged all20/60/pitch/quietHF/harmonic/bridge/OWN gates mandatory. No timing/CPU/default admission.'}
    write_json(output,report);print(json.dumps({'passed':True,'report':str(output)}))
if __name__=='__main__':main()
