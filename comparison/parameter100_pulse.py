#!/usr/bin/env python3
"""Derive/build opt-in C010 from the exact C006-r2 own-source project.

No plugin is loaded and no audio or reference implementation is accessed.
The existing C006 helper supplies the SDK Builder integration. This module
owns only VoxShift's candidate source, definition and derivation provenance.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import shutil

from dsp_lab.provenance import sha256, write_json

try:
    from . import parameter100_native as parent
except ImportError:
    import parameter100_native as parent

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'comparison/native_templates/Parameter100PulseEngine.h'
PARENT_REPORT = ROOT / 'evidence/parameter-100/agent006-build.json'
PARENT_BINARY_SHA = '55bb394a34143a44445b46e09bf8ede881430147a5d1688a7179f3e8b05fc102'
DEFINITION = copy.deepcopy(parent.DEFINITION)
DEFINITION.update({
    'candidate_id': 'C010',
    'algorithm': 'independent-clock-source-centered-localized-pulse-own-source-tdpsola',
    'support_policy': 'immutable S_k=T_k/F_k; no synthesis-gap or neighbor extension',
    'gain_policy': 'birth-snapshot pulseGain_k=F_k/P_k; fixed DC pulse-area compensation, no instantaneous weight or RMS normalization',
    'window_policy': 'Hann .5*(1+cos(pi*u/S_k)) for abs(u)<S_k; zero outside',
    'pulse_equation': 'y(t)=sum_k (F_k/P_k)*Hann((t-s_k)/(T_k/F_k))*x(a_k+F_k*(t-s_k)); t=n-D',
    'pulse_area_identity': '(F/P)*(T/F)/(T/P)=1 for a stationary constant input and known period',
    'support_bound_samples': '2*sample_rate/65',
    'latency_samples': parent.DEFINITION['latency_samples'],
    'control_smoothing': '10 ms one-pole semitones per sample; immutable birth snapshots P/F/T/S/pulseGain',
    'path_switching': 'direct by delayed source-generation eligibility; no STFT crossfade/fill inside qualified pulse intervals',
    'window_zero': 'qualified literal zero pulse sample; no fallback and no divide',
    'read_or_capacity_failure': 'counted hard qualification failure; safe pulse zero on invalid stencil, no hidden STFT substitution',
    'fallback': 'original own-source STFT only for delayed source intervals lacking accepted epochs: acquisition, unvoiced, unsupported modes/control ratios/rates or actual tracker frequency outside [65,1000] Hz',
    'generation_pruning': 'compact all grains only after their actual right support expires at delayed t; input reacquisition must preserve still-needed prior generations',
    'minimum_delay_bound': 'D>=2*sample_rate/65+1+4; contributing future centers scheduled before source-time use',
    'source_excursion_bound': 'abs(q-t)<=2*sample_rate/65+1; history covers delay plus excursion plus stencil',
    'observer_abi_version': 3,
    'headroom_risk': 'F/P ranges [.25,4]; DC area alone does not preserve signal RMS/peaks; no gain fit, clipping or limiter',
    'transition_risk': 'direct grain/fallback eligibility edges and birth-snapshot controls can create discontinuities',
})


def _verify(records):
    for item in records:
        if sha256(item['path']) != item['sha256']:
            raise ValueError('Source/provenance input changed: ' + item['path'])


def generate_project(output, *, parent_report=PARENT_REPORT):
    """Create a new C010 SDK project from source-exact C006-r2.

    ``output`` must not exist. The parent native binary is hashed to identify
    the build but never loaded. Every copied source, parent manifest, parent
    provenance file and generator/template is bound by absolute path+SHA256.
    This candidate retains the eleven-parameter ABI, seven presets, meter and
    state code; only its engine header differs from C006-r2.
    """
    parent.runtime()
    output = Path(output).resolve()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    report_path = Path(parent_report).resolve(strict=True)
    report = json.loads(report_path.read_text())
    if report['definition']['candidate_id'] != 'C006' or report['binary']['sha256'] != PARENT_BINARY_SHA:
        raise ValueError('Expected source-attested C006-r2 report')
    if report['dsp_lab']['source_commit'] != parent.DSP_LAB_COMMIT:
        raise ValueError('Parent build uses an incompatible DSP Lab pin')
    parent_provenance_path = Path(report['model_provenance']['path'])
    _verify([report['binary'], report['manifest'], report['model_provenance'],
             *report['source_files'], *report['framework_files'],
             {key: report['sdk_builder'][key] for key in ('path', 'sha256')}])
    old = json.loads(parent_provenance_path.read_text())
    _verify([old['generator'], old['template'], old['geometry_contract'], *old['parent_files']])
    if old['generator'] != parent.record(parent.__file__):
        raise ValueError('Current shared C006 build helper differs from C006-r2')
    source = Path(report['project'])
    (output / 'src').mkdir(parents=True)
    for item in report['source_files']:
        relative = Path(item['path']).relative_to(source / 'src')
        destination = output / 'src' / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item['path'], destination)
    shutil.copy2(report['manifest']['path'], output / 'plugin.json')
    (output / 'src/Parameter100Engine.h').write_bytes(TEMPLATE.read_bytes())
    provenance = {
        'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
        'definition': DEFINITION, 'build_definitions': old['build_definitions'],
        'generator': parent.record(__file__), 'template': parent.record(TEMPLATE),
        'geometry_contract': old['geometry_contract'],
        'parent_files': [*report['source_files'], report['manifest']],
        'parent_build_report': parent.record(report_path),
        'parent_model_provenance': parent.record(parent_provenance_path),
        'parent_generator': old['generator'], 'parent_template': old['template'],
        'builder_helper': parent.record(parent.__file__),
        'source_files': [parent.record(p) for p in sorted((output / 'src').rglob('*')) if p.is_file()],
        'manifest': parent.record(output / 'plugin.json'), 'project': str(output),
        'source_law': 'C006-r2 entry and LegacyEngine copied byte-for-byte; only engine header is C010 template.',
        'host_loads': 0, 'audio_renders': 0, 'reference_accesses': 0,
    }
    write_json(output / 'model-provenance.json', provenance)
    return provenance


def build_project(project, report_path=None):
    """Build through the unchanged C006 SDK wrapper and bind its identity.

    The compatible model schema supplies complete current source records to
    that helper. Its SDK Builder/compiler argv, framework and source records
    are retained, then augmented with the C010 derivation chain. No hosting.
    """
    project = Path(project).resolve(strict=True)
    provenance = json.loads((project / 'model-provenance.json').read_text())
    additional = [provenance[key] for key in ('parent_build_report', 'parent_model_provenance',
                                             'parent_generator', 'parent_template', 'builder_helper')]
    _verify([*additional, *provenance['parent_files'], provenance['geometry_contract']])
    report = parent.build_project(project, report_path)
    _verify([*additional, *provenance['parent_files'], provenance['geometry_contract']])
    report.update({'pulse_generator': parent.record(__file__),
                   'pulse_template': parent.record(TEMPLATE),
                   'builder_helper': provenance['builder_helper'],
                   'parent_build_report': provenance['parent_build_report'],
                   'parent_model_provenance': provenance['parent_model_provenance'],
                   'parent_source_files': provenance['parent_files']})
    write_json(Path(report_path) if report_path else project / 'build-provenance.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = generate_project(args.project)
    if args.build:
        result = build_project(args.project, args.report)
    print(json.dumps({'status': result['status'], 'project': result['project'],
                      'binary': result.get('binary'), 'host_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
