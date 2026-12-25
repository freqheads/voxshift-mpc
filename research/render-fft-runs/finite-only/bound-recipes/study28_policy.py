"""VoxShift study28 frozen source/policy checks, never a DSP implementation."""
from pathlib import Path
import json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,toolchain
PIN='6fd999b8fa89183fc27d8815918e4b2e60a3b5ca'
OUT=Path(__file__).resolve().parent
STUDY='finite_only'
def ident(path):
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}
def source_map(root):
    return {p.name:sha256(p) for p in sorted(Path(root).iterdir()) if p.is_file()}
def bound():
    package=toolchain()
    if PIN.startswith('PENDING_') or len(PIN)!=40 or package.get('source_commit')!=PIN or package.get('editable_install'):
        raise ValueError('Root must bind and freshly install the immutable noneditable shared28 pin')
    binding=json.loads((OUT/'source-binding28.json').read_text())
    if binding['schema']!='voxshift-render-fft28-source-binding-v1' or binding['study']!=STUDY or binding['shared_pin']!=PIN or binding['dsp_lab']!=package:
        raise ValueError('Final shared28 source/package binding required')
    actual={p.name:sha256(p) for p in sorted((get_include()/'dsp_lab').glob('*.hpp'))}
    if len(actual)!=61 or actual!=binding['shared_headers']:
        raise ValueError('Installed shared28 full61-header closure changed')
    for label,root in binding['source_roots'].items():
        if source_map(root)!=binding['source_files'][label]:raise ValueError(label+' frozen source14 changed')
    if source_map(binding['maintained_candidate_source'])!=binding['source_files']['candidate']:
        raise ValueError('Maintained candidate source14 drifted from frozen study28')
    for item in binding['bound_inputs'].values():
        if ident(item['path'])!=item:raise ValueError('Frozen study input changed: '+item['path'])
    selected=json.loads((OUT/'composition-definitions28-full.json').read_text())
    policy=json.loads((OUT/'render-fft-trial-policy28.json').read_text())
    if policy['shared_api']['immutable_pin']!=PIN:raise ValueError('Final immutable policy pin must match installed package')
    for item in binding['fixtures'].values():
        if ident(item['path'])!=item:raise ValueError('Frozen functional fixture changed')
    frozen=policy['trials'][STUDY]
    if selected!=binding['compositions']['full']['definitions'] or selected!=frozen['compile_definitions'] or len(selected)!=29:
        raise ValueError('Exact29 trial definitions changed')
    if selected['VOXSHIFT_RESEARCH_PITCH_BACKEND']!=2 or selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']!=1:
        raise ValueError('Study28 keeps backend2/startup1')
    active='VOXSHIFT_RESEARCH_FINITE_RENDER_FFT' if STUDY=='finite_only' else 'VOXSHIFT_RESEARCH_RENDER_FFT_BANK'
    inactive='VOXSHIFT_RESEARCH_RENDER_FFT_BANK' if STUDY=='finite_only' else 'VOXSHIFT_RESEARCH_FINITE_RENDER_FFT'
    if selected[active]!=1 or selected[inactive]!=0:raise ValueError('Separate trial active1/inactive0 required')
    return binding,package
