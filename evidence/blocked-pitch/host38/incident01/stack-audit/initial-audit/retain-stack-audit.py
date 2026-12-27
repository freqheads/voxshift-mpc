"""Retain this exact incident audit, then delete only its owned scratch."""
from pathlib import Path
import hashlib
import json
import re
import shutil

from dsp_lab.provenance import sha256, write_json

ROOT=Path('/private/tmp/voxshift-host38')
OUT=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/host38/incident01/stack-audit')
assert not (OUT/'SHA256SUMS.json').exists(), 'Never change a sealed incident record'
OUT.mkdir(parents=True,exist_ok=True)
AUDIT=ROOT/'crash-stack-audit'
cases=['small-stack-frozen01','small-stack-frozen02','small-stack-frozen03',
       'small-stack-fixed01','small-stack-arm64-context01','small-stack-arm64-context02','small-stack-arm64-context03']

def copy(source,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source,target)
    assert sha256(source)==sha256(target)

for source in AUDIT.iterdir():
    if source.is_file() and source.suffix in {'.json','.log','.cpp','.py','.h'}:
        copy(source,OUT/'initial-audit'/source.name)
for name in cases:
    case=ROOT/name
    if (case/'result.json').exists():
        case_record=json.loads((case/'result.json').read_text())
        assert case_record.get('owned_workspace_removed') is True, name+' workspace cleanup not verified'
    else:
        assert name=='small-stack-arm64-context02'
        assert json.loads((case/'runner-cleanup.json').read_text())['removed'] is True
    for source in case.iterdir():
        if source.is_file() and source.name!='native-disassembly.txt':copy(source,OUT/'runs'/name/source.name)
    disassembly=case/'native-disassembly.txt'
    if disassembly.is_file():
        lines=disassembly.read_text().splitlines()
        start=next(i for i,line in enumerate(lines) if '<__ZN15voxshift_detail17NativeHostProfile7serviceEv>:' in line)
        excerpt='\n'.join(lines[start:start+32])+'\n'
        target=OUT/'runs'/name/'native-service-prologue.txt';target.write_text(excerpt)
        write_json(OUT/'runs'/name/'disassembly-retention.json',dict(full_disassembly_sha256=sha256(disassembly),
            full_disassembly_bytes=disassembly.stat().st_size,retained='native-service-prologue.txt',
            reason='Exact prologue retained; full generated disassembly is reproducible from retained source/commands'))

source_dir=OUT/'source';source_dir.mkdir()
for name in ['service-stack-fixture.cpp','run-small-stack.py','verify-full-arm64-frame.py']:
    copy(AUDIT/name,source_dir/name)
copy(ROOT/'small-stack-frozen03/VoxShiftHostProfile.h',source_dir/'frozen/VoxShiftHostProfile.h')
copy(ROOT/'small-stack-fixed01/VoxShiftHostProfile.h',source_dir/'fixed/VoxShiftHostProfile.h')

frozen=json.loads((ROOT/'small-stack-frozen03/result.json').read_text())
fixed=json.loads((ROOT/'small-stack-fixed01/result.json').read_text())
arm=json.loads((ROOT/'small-stack-arm64-context03/result.json').read_text())
assert frozen['source_sha256']==fixed['source_sha256']
assert frozen['driver_sha256']==fixed['driver_sha256']
assert frozen['used_header_sha256']=='356622dff8a6532ac173c196c4145d8e4603f952afcc977377459e250044616b'
assert fixed['used_header_sha256']=='3e980e7ac681f4cc0b0b43faef184738f1e8fe1c9d632aaf271e74c147838eb4'
assert [c['returncode'] for c in frozen['cases']]==[0,138]
assert [c['returncode'] for c in fixed['cases']]==[0,0]
assert [c['service_frame_bytes'] for c in arm['variants']]==[138592,5984]
assert all(row['owned_workspace_removed'] for row in [frozen,fixed,arm])
summary=dict(schema='voxshift-host38-incident-small-stack-audit-v1',
    scope='Offline conditional stack-sensitivity reproduction; actual MPC crash cause unconfirmed',
    dsp_lab_pin='3ef60db5648d3bdf6fcd728e77b0e7751f8469e3',
    frozen_header_sha256=frozen['used_header_sha256'],fixed_header_sha256=fixed['used_header_sha256'],
    fixture_sha256=frozen['source_sha256'],same_cpp_and_controller=True,
    native_platform=frozen['platform'],native_test='Explicit pthread stack; direct private-access supplied service body; no audio/engine prepare',
    execution_order_bytes=[524288,131072],
    frozen_results=[dict(stack=c['requested_stack_bytes'],returncode=c['returncode'],classification=c['classified']) for c in frozen['cases']],
    fixed_results=[dict(stack=c['requested_stack_bytes'],returncode=c['returncode'],classification=c['classified']) for c in fixed['cases']],
    fault_handling='RLIMIT_CORE=0, alternate signal stack, SIGBUS marker and explicit exit138; no core or raw crash dump collected',
    native_service_frames=dict(frozen=134208,fixed=1744),
    arm64_service_frames=dict(frozen=138592,fixed=5984),
    arm64_scope='Full retained complete wrapper source, exact28policy definitions/SDK framework hashes and Cortex-A55 target; actual linked ELFs with strip omitted for symbol identification; not executed or packaged',
    qualified_arm64_identity=json.loads((AUDIT/'summary.json').read_text())['qualified_arm64'],
    cause_limits=['Native macOS SIGBUS is not the observed MPC/Linux SIGSEGV','Actual MPC crash PC and service-thread stack size unavailable','Private fixture bypasses normal start solely to control pthread stack attrs on macOS','No scheduling/deadline/quality/CPU admission result and no device action'],
    fixture_field_note='service_body_unmodified means the fixture never rewrites its supplied header body; the explicitly identified fixed header intentionally differs from frozen source',
    history=['Frozen01 fixture compile failed on keyword-macro warning and Darwin sigemptyset macro; source/diagnostics retained',
             'Frozen02 baseline was valid; controller quote-include precedence was corrected before any candidate test, with fresh frozen03 baseline/dependency proof',
             'ARM context01 compiler returned0 without expected assembly output; no frame result claimed',
             'ARM context02 controller was accidentally limited to1second, return124; interruption receipt retained',
             'ARM context03 full linked source control and fixed variant completed successfully'],
    protected_paths='Production/Git/shared pin, all release/rollback packages, active Git environment and historical tools are outside cleanup scope')
write_json(OUT/'summary.json',summary)
(OUT/'README.md').write_text('''# Host38 offline stack audit\n\nThe frozen Host38 profiler passes a requested 512 KiB service-thread stack and\nfaults with SIGBUS on a requested 128 KiB stack in a macOS arm64 child process.\nThe heap-storage fix passes both with the same C++ fixture, controller and stack\nsequence. Compiler dependencies bind each supplied header. These tests call the\nexact supplied `service()` body through a private-access fixture and never call\naudio processing or engine prepare. macOS has no supported default pthread\nattribute setter here, so this is explicitly not the normal `start()` path.\nCore limits are zero; an alternate-stack handler records only the signal marker\nand exits 128+signal. No raw crash dumps or audio were collected.\n\nFull retained-wrapper ARM64 compile/link and disassembly gives a service frame\nof **138,592 bytes frozen versus 5,984 bytes fixed**. The frozen result matches\nthe exact deployed ARM64 artifact. This comparison uses the original sixteen\nconsumer source files, verified SDK headers, original policy definitions and\nCortex-A55 target. Link stripping was omitted only to retain service symbol\nnames; neither ELF was executed or packaged. Native fixture prologues separately\nshow 134,208 versus 1,744 bytes.\n\n**The actual MPC crash cause remains unconfirmed.** Its crash PC and service\nthread stack bound were unavailable, and this native SIGBUS does not reproduce\nthe observed Linux SIGSEGV. The fixed source remains uninstalled by this audit.\nNo CPU, callback deadline, sound or hardware qualification is established.\n\n`summary.json` gives identities, results and explicit limitations. `runs/`\nretains the successful controls, faults, include dependencies and earlier setup\nfailures. `initial-audit/` preserves qualified/rollback artifact comparison and\nexact ABI/machine-code excerpts. Binaries, caches and full redundant generated\ndisassemblies are excluded. The two large preexisting engine frame allocations\nalso exist in the verified rollback and were not attributed to Host38.\n\nRepeat with the pinned DSP Lab interpreter and a new owned output directory:\n\n```sh\npython -I source/run-small-stack.py --output /private/tmp/new-frozen-stack-case --header source/frozen/VoxShiftHostProfile.h\npython -I source/run-small-stack.py --output /private/tmp/new-fixed-stack-case --header source/fixed/VoxShiftHostProfile.h\n```\n\nThe retained commands use this machine's C++17 SDK wrapper and interpreter.\n`source/verify-full-arm64-frame.py` reconstructs the complete target source from\nthe separately retained preparation archive; its commands and hashes are in\n`runs/small-stack-arm64-context03/`.\n\nCleanup removes only this agent's explicitly listed audit/case scratch after\nverifying every durable copied file. See `cleanup.json` and `SHA256SUMS.json`.\n''')

manifest={p.relative_to(OUT).as_posix():dict(sha256=sha256(p),bytes=p.stat().st_size) for p in sorted(OUT.rglob('*')) if p.is_file()}
for name,binding in manifest.items():assert sha256(OUT/name)==binding['sha256']
write_json(OUT/'retention-before-cleanup.json',dict(all_files_verified=True,files=manifest))
cleanup=[]
for directory in [AUDIT,*[ROOT/name for name in cases]]:
    assert directory.parent==ROOT and not directory.is_symlink()
    entry=dict(path=str(directory),existed=directory.exists())
    if directory.exists():
        files=[p for p in directory.rglob('*') if p.is_file() or p.is_symlink()]
        entry.update(files=len(files),logical_bytes=sum(p.lstat().st_size for p in files))
        shutil.rmtree(directory)
    entry['removed_or_absent']=not directory.exists();assert entry['removed_or_absent'];cleanup.append(entry)
write_json(OUT/'cleanup.json',dict(schema='voxshift-host38-owned-stack-audit-cleanup-v1',durable_files_verified=True,entries=cleanup,
    logical_bytes_removed=sum(e.get('logical_bytes',0) for e in cleanup),protected_paths_preserved=True,
    disposable_case_workspaces_verified_removed=True,no_binaries_caches_audio_or_crash_dumps_retained=True))
for name,binding in manifest.items():assert sha256(OUT/name)==binding['sha256']
final={p.relative_to(OUT).as_posix():dict(sha256=sha256(p),bytes=p.stat().st_size) for p in sorted(OUT.rglob('*')) if p.is_file()}
write_json(OUT/'SHA256SUMS.json',dict(schema='voxshift-host38-stack-audit-digests-v1',files=final))
for name,binding in final.items():assert sha256(OUT/name)==binding['sha256']
print(json.dumps(dict(retained=str(OUT),files=len(final)+1,removed_logical_bytes=sum(e.get('logical_bytes',0) for e in cleanup),sealed=True)))
