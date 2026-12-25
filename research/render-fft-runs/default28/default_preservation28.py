"""Future root source/default preservation with one exact installed shared28.

Uses unchanged existing output fixtures and DSP Lab compare_programs. No opt-in,
callback timing, device/native C ABI export or C++ binary ABI qualification.
"""
from pathlib import Path
import argparse,json,platform,subprocess,time
from dsp_lab.cpp import compare_programs,get_include
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace
OUT=Path(__file__).resolve().parent
OFF=['VOXSHIFT_RESEARCH_FINITE_RENDER_FFT=0','VOXSHIFT_RESEARCH_RENDER_FFT_BANK=0']

def ident(path):return {'path':str(path),'sha256':sha256(path)}
def validate(pin):
    if len(pin)!=40 or any(c not in '0123456789abcdef' for c in pin):raise ValueError('Root actual immutable40hex shared28 pin required')
    binding=json.loads((OUT/'source-binding28.json').read_text());package=toolchain()
    if package.get('source_commit')!=pin or package.get('version')!='1.2.0.dev28' or package.get('editable_install'):raise ValueError('Same fresh installed noneditable shared28 is mandatory for both sides')
    actual={p.name:sha256(p) for p in sorted((get_include()/'dsp_lab').glob('*.hpp'))}
    if actual!=binding['shared_headers'] or len(actual)!=61:raise ValueError('Installed61 headers differ from frozen source28')
    for label,source in binding['source_roots'].items():
        if {p.name:sha256(p) for p in sorted(Path(source).iterdir()) if p.is_file()}!=binding['source_files'][label]:raise ValueError(label+' source14 changed')
    if {p.name:sha256(p) for p in sorted(Path(binding['maintained_current_source']).iterdir()) if p.is_file()}!=binding['source_files']['current']:raise ValueError('Maintained current14 differs from frozen current snapshot')
    for row in binding['fixtures'].values():
        if ident(row['path'])!=row:raise ValueError('Frozen fixture changed')
    for row in binding['bound_inputs'].values():
        if ident(row['path'])!=row:raise ValueError('Frozen prerequisite changed')
    manifest=json.loads((OUT/'preparation-manifest28.json').read_text())
    for relative,digest in manifest['files'].items():
        if sha256(OUT/relative)!=digest:raise ValueError('Prepared recipe/policy changed: '+relative)
    return binding,package

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--pin',required=True);parser.add_argument('--compiler',default='c++');parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    binding,package=validate(args.pin);output=args.output.resolve()
    if output.exists():raise FileExistsError(output)
    flags=['-std=c++17','-O2']
    if platform.system()=='Darwin':
        sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip());flags+=['-isystem',str(sdk/'usr/include/c++/v1')]
    roots={key:Path(value) for key,value in binding['source_roots'].items()};poison=OUT/'fixtures/poison'
    previous=binding['full26_definitions'];common=[f'{key}={value}' for key,value in previous.items()]
    contexts={'production_default':[],'production_explicit_off':list(OFF),'full26_default':list(common),'full26_explicit_off':common+OFF}
    report={'schema':'voxshift-default28-preservation-v1','status':'running','pin':args.pin,'dsp_lab':package,'source_binding':ident(OUT/'source-binding28.json'),'recipe':ident(Path(__file__)),'compiler':args.compiler,'compiler_flags':flags,'started_unix':time.time(),'preprocessor':{},'layouts':{},'render_full_outputs':{},'Studio_full_outputs':{},'passed':False,'scope':'Source-compatible declared C++ use, actual sizeof/alignof/standard-layout snapshots and exact unfitted same-platform fixture outputs. No universal internal weak-template symbol or binary C++ ABI claim; public C native ABI/root host checks separate.'}
    save=lambda:write_json(output,report)
    def compare(source,definitions,fp):
        validate(args.pin)
        extra=[] if fp=='compiler-default' else ['-ffp-contract=off']
        return compare_programs(source,[poison,roots['baseline'],get_include()],[poison,roots['current'],get_include()],compiler=args.compiler,flags=flags+extra+['-D'+value for value in definitions],timeout=240)
    try:
        save()
        # Exact nonblank preprocessed source; blank-line differences are only
        # directive scaffolding. Nonblank text, including string contents, stays exact.
        unit='#include "VoxShiftRenderer.h"\n#include "LowLatencyVoiceEngine.h"\n'
        with audio_workspace() as scratch:
            pp={}
            for name,definitions in contexts.items():
                pp[name]={};report['preprocessor'][name]={}
                for label,root in roots.items():
                    command=[args.compiler,*flags,*['-D'+value for value in definitions],'-I'+str(poison),'-I'+str(root),'-I'+str(get_include()),'-E','-P','-x','c++','-']
                    ran=subprocess.run(command,input=unit,text=True,capture_output=True,timeout=180)
                    row={'argv':command,'returncode':ran.returncode,'stderr':ran.stderr}
                    import hashlib
                    row['raw_preprocessed_sha256']=hashlib.sha256(ran.stdout.encode()).hexdigest()
                    normalized='\n'.join(line for line in ran.stdout.splitlines() if line.strip())+'\n'
                    row['nonblank_preprocessed_sha256']=hashlib.sha256(normalized.encode()).hexdigest()
                    pp[name][label]=normalized;report['preprocessor'][name][label]=row
                    save()
                    if ran.returncode:raise ValueError('Actual default/off preprocessing failed')
                report['preprocessor'][name]['baseline_current_nonblank_exact']=pp[name]['baseline']==pp[name]['current']
                if not report['preprocessor'][name]['baseline_current_nonblank_exact']:raise ValueError('Nonblank preprocessed source differs')
            for label in roots:
                for a,b in [('production_default','production_explicit_off'),('full26_default','full26_explicit_off')]:
                    if pp[a][label]!=pp[b][label]:raise ValueError(label+' default and explicit-off source differ')
            report['default_explicit_off_nonblank_preprocessor_exact']=True
        for fp in ('compiler-default','off'):
            report['layouts'][fp]={}
            for name,definitions in contexts.items():
                result=compare(OUT/'fixtures/layout_probe.cpp',definitions,fp)
                for row in result['variants']:row['layout']=json.loads(row['stderr'].splitlines()[-1])
                report['layouts'][fp][name]=result;save()
                if not result['equal'] or result['variants'][0]['layout']!=result['variants'][1]['layout']:raise ValueError('Actual layout or source-use snapshot differs')
            render=compare(OUT/'fixtures/render_fft_policy_probe.cpp',common+OFF,fp)
            for row in render['variants']:
                row['functional']=json.loads(row['stderr'].splitlines()[-1])
                if not row['functional']['passed'] or row['functional']['finite_feature'] or row['functional']['bank_feature']:raise ValueError('Both-off existing actual-engine fixture failed')
            report['render_full_outputs'][fp]=render;save()
            if not render['equal']:raise ValueError('Full actual-engine both-off float output differs')
            report['Studio_full_outputs'][fp]={}
            for profile in (0,1,2):
                # Same unchanged rates/controls/automation/reset/tails as runtime_reuse.py.
                result=compare(OUT/'fixtures/runtime_reuse_probe.cpp',['VOXSHIFT_EXPERIMENTAL_FORMANT='+str(profile)],fp)
                report['Studio_full_outputs'][fp][str(profile)]=result;save()
                if not result['equal']:raise ValueError('Unchanged Studio runtime profile full output differs')
        report.update(status='passed_declared_source_layout_exact_output_cohort',passed=True)
    except BaseException as error:
        report.update(status='failed_retained',error=repr(error));raise
    finally:
        report['ended_unix']=time.time();report['temporary_cleanup']='Existing DSP Lab compare_programs/audio_workspace scopes own and remove temporary binaries/preprocessed buffers/audio';save()
    print(output)
if __name__=='__main__':main()
