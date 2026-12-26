#!/usr/bin/env python3
"""VoxShift build choices and requested build receipts.

This adapter owns the VoxShift schema/mappings. DSP Lab supplies provenance,
hashes and atomic report output. Receipts label requested settings and do not
claim to introspect compiled policy. No plugin is loaded.
"""
import json
from pathlib import Path
import re

PROJECT = Path(__file__).resolve().parents[1]
TABLE = PROJECT / 'runtime-policies.json'


def policies():
    table = json.loads(TABLE.read_text())
    if table['schema'] != 'voxshift-runtime-build-policies-v1':
        raise ValueError('Unsupported VoxShift runtime policy table')
    return {row['name']: row for row in table['policies']}


def select(name, renderer, *, formant_model='original', explicit=True):
    """Validate the product's accepted build composition, without side effects."""
    rows = policies()
    if name not in rows:
        raise ValueError('Unknown runtime profile: ' + str(name))
    row = dict(rows[name])
    if row['renderer'] != 'any' and renderer != row['renderer']:
        raise ValueError('--runtime-profile ' + name + ' requires --renderer rolling')
    if explicit and formant_model != 'original':
        raise ValueError('--runtime-profile cannot be combined with experimental formant models')
    return dict(row, renderer=renderer, explicit=explicit)


def definitions(request):
    """Return compiler definitions, keeping an implicit strict build untouched."""
    if not request['explicit']:
        return []
    values = ['VOXSHIFT_RUNTIME_PROFILE=' + str(request['profile']),
              'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=' + str(request['paired_real_fft']),
              'VOXSHIFT_RESEARCH_CACHED_READ_SESSION=' + str(request['cached_read_session'])]
    if request.get('certified_periodic'):
        values.append('VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC=1')
    if request.get('hybrid_analysis_worker'):
        if request['renderer'] != 'rolling' or request['name'] != 'paired-session':
            raise ValueError('Hybrid analysis requires common rolling paired-session')
        values += ['VOXSHIFT_HYBRID_ANALYSIS_WORKER=1', 'VOXSHIFT_RESEARCH_PITCH_BACKEND=6',
                   'VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1']
    return values


def required_headers(request):
    names = ['runtime.hpp']
    if request['profile']:
        names += ['runtime_pitch_neumaier.hpp', 'runtime_resampling_float.hpp',
                  'runtime_certified_history.hpp']
    if request['profile'] >= 3:
        names += ['runtime_cached_chebyshev_history.hpp']
    if request['paired_real_fft']:
        names += ['runtime_paired_real_fft.hpp']
    if request.get('certified_periodic'):
        names += ['runtime_certified_periodic.hpp']
    if request.get('hybrid_analysis_worker'):
        names += ['rt_bounded_worker.hpp', 'runtime_blocked_yin.hpp']
    return names


def check_headers(request, include_root):
    """Check declared capabilities before skin generation or compilation.

    Compilation remains the authority for C++ signatures. This early check gives
    an actionable missing-pin error instead of silently using an old route.
    """
    include_root = Path(include_root)
    for name in required_headers(request):
        if not (include_root / 'dsp_lab' / name).is_file():
            raise ValueError('Pinned DSP Lab lacks ' + name + '; install the matching requirements pin')
    if request['cached_read_session']:
        text = (include_root / 'dsp_lab/runtime_cached_chebyshev_history.hpp').read_text()
        if 'beginReadSession(' not in text:
            raise ValueError('Pinned DSP Lab lacks ReadSession; update both requirements to the qualified published pin')
    if request.get('certified_periodic'):
        text = (include_root / 'dsp_lab/runtime_resampling_float.hpp').read_text()
        if 'readCertifiedFloatPeriodicsWithPolicy(' not in text:
            raise ValueError('Pinned DSP Lab lacks certified periodic reads; install the matching requirements pin')


def check_installed(request, root):
    from dsp_lab.cpp import get_include
    from dsp_lab.provenance import toolchain
    root = Path(root)
    pins = []
    for name in ('requirements-build.txt', 'requirements-dsp-lab.txt'):
        matches = re.findall(r'dsp-lab\.git@([0-9a-f]{40})\b', (root / name).read_text())
        if len(matches) != 1:
            raise ValueError(name + ' must select one full DSP Lab Git pin')
        pins.append(matches[0])
    actual = toolchain()
    if pins[0] != pins[1] or actual.get('source_commit') != pins[0] or actual.get('editable_install'):
        raise ValueError('Install both matching requirements pins in this interpreter; archived/editable environments are not substituted')
    check_headers(request, get_include())
    return actual


def record_request(request, binaries, output, *, entry_arguments=()):
    from dsp_lab.cpp import get_include
    from dsp_lab.provenance import sha256, toolchain, write_json
    rows = []
    for binary in binaries:
        binary = Path(binary).resolve(strict=True)
        rows.append({'artifact': str(binary), 'sha256': sha256(binary)})
    if not rows:
        raise ValueError('No actual build artifacts were supplied')
    include_root = get_include()
    receipt = {'schema': 'voxshift-runtime-build-request-v1', 'requested': request,
               'requested_definitions': definitions(request), 'artifacts': rows,
               'artifact_scope': 'Always-built native verification artifact only; ARM and MPC desktop binaries are not attributed by this receipt',
               'dsp_lab': toolchain(), 'shared_include_root': str(include_root),
               'shared_headers_sha256': {name: sha256(include_root / 'dsp_lab' / name)
                                        for name in required_headers(request)},
               'entry_arguments': list(entry_arguments),
               'compiled_policy_verified': False,
               'proof_scope': 'Requested build settings and artifact provenance only; actual compiled backend/FP policy requires compiler macro, dependency, class/IR receipts',
               'qualification': 'Opt-in development build; no CPU, listening, physical latency or default-promotion claim'}
    write_json(output, receipt)
    return receipt

