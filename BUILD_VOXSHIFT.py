#!/usr/bin/env python3
"""Build and verify VoxShift; run from any directory. Python 3.9+."""
import argparse
import os
import shutil
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
os.chdir(root)
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--native', action='store_true', help='Host tests only; produces no MPC ARM installer')
ap.add_argument('--desktop', action='store_true', help='Also build the MPC desktop plugin for this computer')
ap.add_argument('--renderer', choices=('rolling', 'rolling-independent', 'studio'),
                help='Build-time renderer: Studio default, rolling shared tracker, or rolling-independent guided stereo')
ap.add_argument('--formant-model', choices=('original', 'minimum-phase', 'psola'), default='original',
                help='Opt-in research DSP; experimental models require --native and are not packaged')
args = ap.parse_args()
renderer = args.renderer or 'studio'
if args.formant_model != 'original' and renderer != 'studio':
    ap.error('Experimental formant models require --renderer studio')
if args.native and args.desktop:
    ap.error('--desktop requires the full build; omit --native')
if args.formant_model != 'original' and not args.native:
    ap.error('Experimental formant models require --native; no experimental MPC installer is produced')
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

