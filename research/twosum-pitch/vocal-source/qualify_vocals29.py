#!/usr/bin/env python3
"""Root-owned Mac native29 adapter for the reviewed private54 policy.

Source preparation does not import this module or access private material.
The original runner owns cohort selection, raw transport, metrics and cleanup.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import sys

HERE=Path(__file__).resolve().parent
QUALIFICATION=Path('/private/tmp/voxshift-twosum29-qualification')
CONSUMER=Path('/private/tmp/voxshift-rolling-twosum29')
BINDING=HERE/'public-source-binding29.json'
PIN='a565afbbbfeeaeebe193451c12f1a19dc6deb69a'


def public_dependencies():
    from dsp_lab.provenance import sha256
    value=json.loads(BINDING.read_text())
    for row in value['public_dependencies'].values():
        path=Path(row['path'])
        if not path.is_file() or sha256(path)!=row['sha256']:
            raise ValueError('Reviewed public native29 dependency changed')
    return value


def current_build_binding(path):
    # Called by the original runner before acquisition metadata or any payload.
    # At capture this runs inside its existing private failure/report guard.
    public=public_dependencies()
    sys.path.insert(0,str(QUALIFICATION))
    from twosum29_policy import STUDY,bound,ident
    from admit_twosum29 import functional_admission,process
    binding,package=bound();build=functional_admission()
    if ident(path)!=public['public_dependencies']['build29']:
        raise ValueError('Only the reviewed current29 build is accepted')
    if (build['source_binding']!=ident(QUALIFICATION/'source-binding29.json')
            or build['definitions_file']!=ident(QUALIFICATION/'composition-definitions29-full.json')
            or build['definitions']!={'reference':binding['reference_definitions'],
                'candidate':[f'{key}={value}' for key,value in binding['compositions']['full']['definitions'].items()]}
            or build['dsp_lab']!=package):
        raise ValueError('Exact29 COMMON5/full27 source/definition/package binding required')
    native_path=QUALIFICATION/'native-admission29.json'
    native=json.loads(native_path.read_text());native_process=process('native-preflights')
    if (ident(native_path)!=public['public_dependencies']['native_admission29']
            or native.get('schema')!='voxshift-twosum29-admission-v1'
            or native.get('study')!=STUDY or native.get('target')!='native'
            or native.get('full60_quality_pitch_bridge_gate_pass') is not True
            or native.get('complete_ARM_callback_gate_pass') is not False
            or native.get('source_process')!=ident(QUALIFICATION/'process-native-preflights29.json')
            or native.get('summary')!=native_process['artifact']):
        raise ValueError('Matching completed native-only60/pitch12/quality20/bridge admission required')
    if native['summary']!=ident(native['summary']['path']):
        raise ValueError('Admitted native summary changed')
    libraries={}
    for label in ('reference','candidate'):
        project=Path(build['projects'][label]['path']);source=project/'src'
        from dsp_lab.provenance import sha256
        if {p.name:sha256(p) for p in source.iterdir() if p.is_file()}!=binding['source_files'][label]:
            raise ValueError('Frozen native build source14 changed')
        if 'settings.minimumRenderPitchHz = 110.;' not in (source/'VoxShiftRenderer.h').read_text():
            raise ValueError('Existing confirmed110 route policy required')
        relative='build/native/voxshift.dylib';library=project/relative
        if sha256(library)!=build['projects'][label]['binaries'][relative]:
            raise ValueError('Exact source-bound native SDK library required')
        libraries[label]=ident(library)
    return build,libraries


def reviewed_runner():
    # Stdlib-only import of the exact reviewed source. Its top-level code only
    # defines constants/functions; all acquisition/audio work remains deferred.
    public=json.loads(BINDING.read_text())
    path=Path(public['public_dependencies']['reviewed_runner25']['path'])
    import hashlib
    if hashlib.sha256(path.read_bytes()).hexdigest()!=public['public_dependencies']['reviewed_runner25']['sha256']:
        raise ValueError('Reviewed private54 runner source changed')
    spec=importlib.util.spec_from_file_location('voxshift_reviewed_private54_policy',path)
    runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
    runner.PIN=PIN
    runner.ROOT=CONSUMER
    runner.COMPOSITION=QUALIFICATION/'composition-definitions29-full.json'
    runner.SOURCE_BINDING=QUALIFICATION/'source-binding29.json'
    runner.__file__=str(Path(__file__).resolve())
    runner.build_binding=current_build_binding
    # HERE, MANIFEST, IDS, RATE/BLOCK, ORDER, HARMONICS, all capture/verification
    # bodies and the unchanged quality25 adapter remain the original policy.
    return runner


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    prepare=commands.add_parser('prepare')
    prepare.add_argument('--build',type=Path,default=QUALIFICATION/'build29-full.json')
    prepare.add_argument('--output',type=Path,required=True)
    capture=commands.add_parser('capture')
    capture.add_argument('--freeze',type=Path,required=True)
    capture.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if sys.platform!='darwin':raise ValueError('Existing workflow is local Mac-only')
    runner=reviewed_runner()
    return getattr(runner,args.command)(args)


if __name__=='__main__':raise SystemExit(main())
