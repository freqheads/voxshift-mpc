"""Compile isolated consumer objects and inspect A55 code; never link/run/time."""
from pathlib import Path
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from dsp_lab.cpp import get_include
from dsp_lab.inspection import inspect_binary
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parent
Q = Path('/private/tmp/voxshift-interleave30-qualification')


def main():
    receipt_path = ROOT/'a55-codegen-receipt32.json'
    if receipt_path.exists():
        raise FileExistsError(receipt_path)
    native = json.loads((ROOT/'native-receipt32.json').read_text())
    assert native['all_five_comparisons_exact'] and native['owned_workspace_removed']
    for path, digest in native['sources'].items():
        assert sha256(path) == digest, path
    binding = json.loads((Q/'source-binding30.json').read_text())
    assert toolchain() == binding['dsp_lab']
    for item in binding['compiler_files'].values():
        assert sha256(item['path']) == item['sha256'], item['path']
    assert {p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')} == binding['shared_headers']
    source = Path(binding['source_roots']['current'])
    assert {p.name:sha256(p) for p in source.iterdir() if p.is_file()} == binding['source_files']['current']
    original_log = Q/'candidate-build30.log'
    lines = [line.strip()[2:] for line in original_log.read_text().splitlines()
             if line.strip().startswith('$ ') and '-target aarch64-linux-gnu.2.31' in line]
    assert len(lines) == 1
    recorded = shlex.split(lines[0])
    assert recorded[:4] == [str(Path(sys.executable)), '-m', 'ziglang', 'c++']
    assert '-mcpu=cortex_a55' in recorded and '-O2' in recorded
    definitions = json.loads((Q/'composition30-candidate5.json').read_text())
    assert {p[2:].split('=',1)[0]:int(p.split('=',1)[1]) for p in recorded if p.startswith('-D')} == definitions
    objdump = Path('/Library/Developer/CommandLineTools/usr/bin/llvm-objdump')
    version = subprocess.run([str(objdump),'--version'],capture_output=True,text=True,check=True)
    receipt = {'status':'compiling_objects_only','source':str(Path(__file__)),
        'source_sha256':sha256(__file__),'dsp_lab':toolchain(),
        'native_receipt_sha256':sha256(ROOT/'native-receipt32.json'),
        'original_sdk_compile_log':{'path':str(original_log),'sha256':sha256(original_log)},
        'recorded_sdk_argv':recorded,'compiler_files':binding['compiler_files'],
        'objdump':{'path':str(objdump),'sha256':sha256(objdump),'version':version.stdout},
        'definitions':definitions,'runs':[],
        'scope':'Actual full VoxShift.cpp A55 object code, production/off; no link, SDK build, host load, execution or timing.'}
    write_json(receipt_path,receipt)
    workspace = None
    try:
        with audio_workspace() as owned:
            workspace = owned
            os.environ['PATH'] = binding['environment_bin']+os.pathsep+os.environ['PATH']
            os.environ['ZIG_GLOBAL_CACHE_DIR'] = str(owned/'zig-global')
            os.environ['ZIG_LOCAL_CACHE_DIR'] = str(owned/'zig-local')
            for flag in (0,1):
                tree = owned/('flag'+str(flag))
                shutil.copytree(source,tree)
                # Same tested proposal source in both; flag0 preserves original path.
                shutil.copyfile(ROOT/'candidate/AdaptiveVoiceTracker.h',tree/'AdaptiveVoiceTracker.h')
                for contraction in ('production','off'):
                    name = contraction+'-flag'+str(flag)
                    output = owned/(name+'.o')
                    command = []
                    skip = False
                    dropped = []
                    project_source = str(Q/'projects30/candidate/src')
                    for token in recorded:
                        if skip:
                            dropped.append(token); skip=False; continue
                        if token in ('-o','-MF'):
                            dropped.append(token); skip=True; continue
                        if token in ('-shared','-MD') or token.startswith('-Wl,'):
                            dropped.append(token); continue
                        if token == project_source+'/VoxShift.cpp':
                            dropped.append(token); continue
                        if token == '-I'+project_source:
                            token = '-I'+str(tree)
                        command.append(token)
                    command += ['-DVOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT='+str(flag)]
                    if contraction == 'off':
                        command += ['-ffp-contract=off']
                    command += ['-c',str(tree/'VoxShift.cpp'),'-o',str(output)]
                    print('Compiling isolated A55 object',name,flush=True)
                    ran = subprocess.run(command,capture_output=True,text=True,timeout=180)
                    row = {'name':name,'argv':command,'returncode':ran.returncode,
                        'stdout':ran.stdout,'stderr':ran.stderr,
                        'original_link_output_dependency_tokens_removed_for_object_only':dropped}
                    receipt['runs'].append(row);write_json(receipt_path,receipt)
                    if ran.returncode:
                        raise RuntimeError('Isolated A55 object compile failed')
                    disassembly = inspect_binary(output,mode='disassemble',tool=str(objdump))
                    # Relocation metadata gives symbolic destinations for unresolved calls.
                    reloc_argv = [str(objdump),'-r',str(output)]
                    reloc = subprocess.run(reloc_argv,capture_output=True,text=True,check=True,timeout=30)
                    text = disassembly['stdout']
                    parts = re.split(r'(?m)^(?=[0-9a-f]+ <)',text)
                    selected = [p for p in parts if re.match(r'[0-9a-f]+ <[^\n]*(?:AdaptiveVoiceTracker|CrossingPeriodHints|RealtimeEngine)',p)]
                    excerpt = ROOT/(name+'-relevant-disassembly.txt')
                    excerpt.write_text('\n'.join(selected))
                    reloc_path = ROOT/(name+'-relocations.txt')
                    reloc_path.write_text(reloc.stdout)
                    row.update(object_sha256=sha256(output),object_bytes=output.stat().st_size,
                        disassembly_command=disassembly['command'],disassembly_exit_zero_via_check_true=True,
                        disassembly_stdout_sha256=hashlib.sha256(text.encode()).hexdigest(),
                        disassembly_lines=len(text.splitlines()),selected_function_count=len(selected),
                        excerpt={'path':str(excerpt),'sha256':sha256(excerpt)},
                        relocation_command=reloc_argv,relocation_returncode=reloc.returncode,
                        relocation_stderr=reloc.stderr,
                        relocations={'path':str(reloc_path),'sha256':sha256(reloc_path)})
                    write_json(receipt_path,receipt)
        receipt['status']='objects_disassembled_not_executed_pending_interpretation'
    except Exception as error:
        receipt.update(status='failed_retained',error_type=type(error).__name__,error=str(error))
        raise
    finally:
        receipt['owned_objects_sources_and_zig_caches_removed'] = workspace is None or not workspace.exists()
        receipt['frozen_source14_unchanged'] = {p.name:sha256(p) for p in source.iterdir() if p.is_file()} == binding['source_files']['current']
        receipt['installed59_headers_unchanged'] = {p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')} == binding['shared_headers']
        receipt['native_validated_sources_unchanged'] = all(sha256(p)==h for p,h in native['sources'].items())
        write_json(receipt_path,receipt)
    print(receipt_path,flush=True)


if __name__=='__main__':
    main()
