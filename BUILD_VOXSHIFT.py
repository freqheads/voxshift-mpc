#!/usr/bin/env python3
"""Build and verify VoxShift; run from any directory. Python 3.9+."""
import argparse
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
os.chdir(root)
sys.path.insert(0, str(root / 'plugins/VoxShift/scripts'))
import runtime_build
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--native', action='store_true', help='Host tests only; produces no MPC ARM installer')
ap.add_argument('--desktop', action='store_true', help='Also build the MPC desktop plugin for this computer')
ap.add_argument('--renderer', choices=('rolling', 'rolling-independent', 'studio'),
                help='Build-time renderer: Studio default, rolling shared tracker, or rolling-independent guided stereo')
ap.add_argument('--runtime-profile', choices=tuple(runtime_build.policies()),
                help='Explicit experimental runtime composition; non-strict choices require --renderer rolling')
ap.add_argument('--hybrid-analysis-worker', action='store_true',
                help='Research-only detached YIN worker; requires rolling and paired-session; does not qualify production use')
ap.add_argument('--print-build-policy', action='store_true',
                help='Print requested settings only and exit before skin generation, compilation or packaging')
ap.add_argument('--formant-model', choices=('original', 'minimum-phase', 'psola'), default='original',
                help='Opt-in research DSP; experimental models require --native and are not packaged')
args = ap.parse_args()
renderer = args.renderer or 'studio'
if args.hybrid_analysis_worker and (renderer != 'rolling' or args.runtime_profile != 'paired-session'):
    ap.error('--hybrid-analysis-worker requires --renderer rolling --runtime-profile paired-session')
if args.formant_model != 'original' and renderer != 'studio':
    ap.error('Experimental formant models require --renderer studio')
if args.native and args.desktop:
    ap.error('--desktop requires the full build; omit --native')
if args.formant_model != 'original' and not args.native:
    ap.error('Experimental formant models require --native; no experimental MPC installer is produced')
try:
    runtime = runtime_build.select(args.runtime_profile or 'strict', renderer,
        formant_model=args.formant_model, explicit=args.runtime_profile is not None)
except ValueError as error:
    ap.error(str(error))
if args.hybrid_analysis_worker:
    runtime['hybrid_analysis_worker'] = True
requested_definitions = runtime_build.definitions(runtime)
if args.print_build_policy:
    print(json.dumps({'requested': runtime, 'requested_definitions': requested_definitions,
        'hybrid_analysis_worker': args.hybrid_analysis_worker,
        'compiled_policy_verified': False, 'planning_only': True}, indent=2))
    raise SystemExit(0)
if args.runtime_profile is not None:
    try:
        runtime_build.check_installed(runtime, root)
    except (ImportError, OSError, ValueError) as error:
        ap.error(str(error))
os.environ.setdefault('ZIG_GLOBAL_CACHE_DIR', str(root / '.sdk-tools/zig-global'))
os.environ.setdefault('ZIG_LOCAL_CACHE_DIR', str(root / '.sdk-tools/zig-local'))
try:
    import ziglang
    os.environ.setdefault('ZIG', sys.executable)
except ImportError:
    pass
project = Path('plugins/VoxShift')
def run(*cmd):
    subprocess.run([str(c) for c in cmd], check=True)

run(sys.executable, root / 'mpc-skin/scripts/generate_skin.py')
previous_skins = project / 'build/FreqHeads - VST - VoxShift/Plugin Skins'
if previous_skins.exists():
    shutil.rmtree(previous_skins)
cmd = [sys.executable, 'scripts/build.py', project,
       '--define', 'VOXSHIFT_STUDIO_RENDERER=' + str(int(renderer == 'studio')),
       '--define', 'VOXSHIFT_GUIDED_STEREO_RENDERER=' + str(int(renderer == 'rolling-independent'))]
for definition in requested_definitions:
    cmd += ['--define', definition]
if args.formant_model != 'original':
    model = {'minimum-phase': 1, 'psola': 2}[args.formant_model]
    cmd += ['--define', f'VOXSHIFT_EXPERIMENTAL_FORMANT={model}']
if args.native:
    cmd += ['--target', 'native', '--toolchain', 'gcc']
elif sys.platform == 'darwin':
    cmd += ['--native-toolchain', 'system']
if args.desktop:
    cmd += ['--desktop', '--desktop-platforms', 'this']
    if sys.platform == 'darwin':
        cmd += ['--mac-sign', 'adhoc']
run(*cmd)
host = Path('.sdk-tools/host_sim.exe' if os.name == 'nt' else '.sdk-tools/host_sim').resolve()
suffix = '.dll' if os.name == 'nt' else ('.dylib' if sys.platform == 'darwin' else '.so')
plugin = project / 'build/native' / ('voxshift' + suffix)
if args.runtime_profile is not None:
    # The native verification library is always produced in this invocation.
    # Do not attribute pre-existing ARM/desktop files to the current request.
    runtime_build.record_request(runtime, [plugin], project / 'build/runtime-build-policy.json',
        entry_arguments=sys.argv)
run(host, plugin, 'test', '--seconds', '3', '--wav', project / 'build/host-test.wav')
# verify_audio.py takes explicit host/library paths for portability.
run(sys.executable, project / 'scripts/verify_audio.py', '--plugin', plugin, '--host', host,
    '--renderer', renderer)
if args.native:
    shutil.copytree(project / 'skins', project / 'build/FreqHeads - VST - VoxShift/Plugin Skins', dirs_exist_ok=True)
run(sys.executable, 'mpc-skin/scripts/preview_ui.py', project)
if not args.native:
    run(sys.executable, 'scripts/package.py', project)
print('Native verification complete.' if args.native else 'MPC package built and host-verified; hardware test still required.')

