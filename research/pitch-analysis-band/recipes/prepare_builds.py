"""VoxShift detector-band A/B composition using DSP Lab's SDK build adapter."""
from pathlib import Path
import contextlib
import difflib
import importlib.util
import os
import shutil
import sys
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
OUT = Path(__file__).resolve().parent
PIN = 'a9406cb434876ba8ab3d977e418b573e49b562d4'

def main():
    assert toolchain()['source_commit'] == PIN
    spec = importlib.util.spec_from_file_location('pitch_band_build', ROOT/'plugins/VoxShift/scripts/runtime_build.py')
    mapping = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mapping)
    request = mapping.select('paired-session', 'rolling', explicit=True)
    mapping.check_installed(request, ROOT)
    definitions = ['VOXSHIFT_STUDIO_RENDERER=0', 'VOXSHIFT_GUIDED_STEREO_RENDERER=0', *mapping.definitions(request)]
    report = dict(schema='voxshift-pitch-band-build-v1', status='preparing',
                  objective='Only detector cutoffs differ; complete native/ARM64 SDK callback comparison.',
                  dsp_lab=toolchain(), definitions=definitions, projects={},
                  shared_headers={p.name:sha256(p) for p in sorted((get_include()/'dsp_lab').glob('*.hpp'))},
                  sdk_files={str(p.relative_to(ROOT)):sha256(p) for directory in ('framework','scripts')
                             for p in sorted((ROOT/directory).rglob('*'))
                             if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.h','.cpp','.hpp','.map')},
                  preparer_sha256=sha256(Path(__file__)))
    for variant in ('reference', 'candidate'):
        project=OUT/'projects'/variant
        project.mkdir(parents=True, exist_ok=False)
        shutil.copytree(ROOT/'plugins/VoxShift/src', project/'src')
        shutil.copyfile(ROOT/'plugins/VoxShift/plugin.json',project/'plugin.json')
        if variant == 'reference':
            header=project/'src/LowLatencyVoiceEngine.h'
            text=header.read_text()
            for before,after in [
                ('section(rate_,70.,true)', 'section(rate_,80.,true)'),
                ('section(rate_,std::min(15000.,rate_*.475),false)', 'section(rate_,std::min(10000.,rate_*.475),false)')]:
                assert text.count(before)==2, (before,text.count(before))
                text=text.replace(before,after)
            header.write_text(text)
        report['projects'][variant]={'path':str(project),'source_headers':{p.name:sha256(p) for p in sorted((project/'src').glob('*')) if p.is_file()}}
    left=(OUT/'projects/reference/src/LowLatencyVoiceEngine.h').read_text()
    right=(OUT/'projects/candidate/src/LowLatencyVoiceEngine.h').read_text()
    report['source_diff']=''.join(difflib.unified_diff(left.splitlines(True),right.splitlines(True),fromfile='reference80-10k',tofile='candidate70-15k'))
    assert all(report['projects']['reference']['source_headers'][name]==digest for name,digest in report['projects']['candidate']['source_headers'].items() if name!='LowLatencyVoiceEngine.h')
    write_json(OUT/'build.json',report)
    os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'zig-global')
    os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/'zig-local')
    for variant in ('reference','candidate'):
        project=Path(report['projects'][variant]['path'])
        with (OUT/(variant+'-build.log')).open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            result=run_mpc_build(ROOT,[str(project),'--target','arm64','--toolchain','zig','--native-toolchain','system',
                '--zig',sys.executable,'--no-presets','--no-ui','--no-validate','--verbose'],
                extra_flags=['-D'+value for value in definitions],
                target_flags={'native':['-MD','-MF',str(OUT/(variant+'-native.d'))],
                              'arm64':['-MD','-MF',str(OUT/(variant+'-arm64.d'))]})
        assert result==0, result
        binaries=[p for p in (project/'build').rglob('*') if p.is_file() and p.suffix in ('.dylib','.so')]
        report['projects'][variant]['binaries']={str(p.relative_to(project)):sha256(p) for p in sorted(binaries)}
        assert len(binaries)==2, binaries
        report['projects'][variant]['build_log_sha256']=sha256(OUT/(variant+'-build.log'))
        write_json(OUT/'build.json',report)
        print(variant, 'built', flush=True)
    report['status']='built-no-timing'
    write_json(OUT/'build.json',report)

if __name__=='__main__':
    main()
