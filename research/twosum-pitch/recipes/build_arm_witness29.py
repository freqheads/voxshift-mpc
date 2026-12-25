"""Build only the frozen actual-member lifecycle witness for future ARM checks.
Two selectors share current29 source; this does not run or qualify the device.
"""
from pathlib import Path
import argparse,json,os,subprocess,sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from twosum29_policy import OUT,bound,ident,arm_authorization

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-authorization',type=Path,required=True);args=p.parse_args()
    b,package=bound();authorization=ident(args.root_authorization);arm_authorization(authorization);build=json.loads((OUT/'build29-full.json').read_text())
    if build['status']!='built-no-timing' or build['source_binding']!=ident(OUT/'source-binding29.json') or build['dsp_lab']!=package:raise ValueError('Fresh29 SDK candidate source binding required')
    source=OUT/'fixtures/engine29.cpp';src=Path(build['projects']['candidate']['path'])/'src'
    if {p.name:sha256(p) for p in src.iterdir() if p.is_file()}!=b['source_files']['candidate']:raise ValueError('Built source14 changed')
    output=OUT/'arm-witness-build29.json'
    if output.exists():raise FileExistsError(output)
    os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'zig29-witness-global');os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/'zig29-witness-local')
    report={'schema':'voxshift-twosum29-arm-witness-build-v1','dsp_lab':package,'source_binding':ident(OUT/'source-binding29.json'),'build_receipt':ident(OUT/'build29-full.json'),'witness_source':ident(source),'authorization':authorization,'builds':{}}
    for selector in (2,4):
        definitions=dict(b['compositions']['full']['definitions'],VOXSHIFT_RESEARCH_PITCH_BACKEND=selector)
        binary=OUT/('engine29-selector'+str(selector)+'-arm64')
        command=[sys.executable,'-m','ziglang','c++','-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55','-std=c++17','-O2','-DVOXSHIFT_REALTIME_TEST_ACCESS=1',*['-D'+k+'='+str(v) for k,v in definitions.items()],'-I'+str(src),'-I'+str(get_include()),'-MD','-MF',str(OUT/('engine29-selector'+str(selector)+'-arm64.d')),str(source),'-o',str(binary)]
        ran=subprocess.run(command,capture_output=True,text=True,timeout=240)
        row={'argv':command,'returncode':ran.returncode,'stdout':ran.stdout,'stderr':ran.stderr}
        if binary.is_file():row.update(ident(binary))
        report['builds'][str(selector)]=row;write_json(output,report)
        if ran.returncode:raise SystemExit(ran.returncode)
    report['status']='built_not_executed';write_json(output,report);print(output)
if __name__=='__main__':main()
