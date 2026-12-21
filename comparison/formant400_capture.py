#!/usr/bin/env python3
"""Capture one sealed F400 reference matrix and the two exact comparators.

Plugin-specific freeze and matrix policy only: formant_study and DSP Lab retain
all hosting, transport, capture archives and metrics. See FORMANT400_CAPTURE_API.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace

from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from candidate_host import PARAMETERS
import formant_study as study
import formant200_validation as common
import formant300_validation as wrapper

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'evidence/formant-400'
PRIVATE_SHA256 = 'f6e871466514f919e6168cc15daf94c8c67f318880926c716b8b6776825b949f'


def record(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def destinations(args):
    """Refuse reused/overlapping destinations before reading any freeze file."""
    paths = [Path(getattr(args, name)).resolve() for name in
             ('output_root', 'execution_manifest', 'report')]
    for original, path in zip((args.output_root, args.execution_manifest, args.report), paths):
        if path.exists() or Path(original).is_symlink():
            raise FileExistsError('Capture destination already exists: ' + str(path))
    if len(set(paths)) != 3 or any(a in b.parents or b in a.parents
                                 for i, a in enumerate(paths) for b in paths[i + 1:]):
        raise ValueError('Capture root, execution manifest and report must be separate paths')
    return paths


def attest(frozen):
    """Complete public-only preflight; never read/hash the private manifest here."""
    if frozen.get('status') != 'frozen_before_fresh_validation':
        raise ValueError('Complete source/binary freeze must precede private access')
    adapter = common.checked_file(frozen['capture_adapter'])
    if adapter != Path(__file__).resolve():
        raise ValueError('Capture adapter differs from sealed entry point')
    if (common.checked_file(frozen['validation_adapter']) != Path(common.__file__).resolve()
            or frozen['validation_policy'] != common.policy()):
        raise ValueError('Sealed validation adapter/policy differs')
    public_records = {
        'reserved_metadata': PUBLIC / 'reserved-metadata.json',
        'reserved_manifest_schema': PUBLIC / 'reserved-manifest-schema.json',
        'experiment_protocol': PUBLIC / 'PROTOCOL.md',
        'validation_protocol': PUBLIC / 'validation-protocol.md',
    }
    for name, expected in public_records.items():
        if common.checked_file(frozen[name]) != expected.resolve(strict=True):
            raise ValueError('F400 public artifact differs: ' + name)
    metadata = study.read_json(public_records['reserved_metadata'])
    if (metadata['schema'] != 'voxshift-f400-reserved-metadata-v1'
            or metadata['private_manifest_sha256'] != PRIVATE_SHA256
            or frozen['private_manifest_sha256'] != PRIVATE_SHA256
            or frozen['private_manifest_path'] != metadata['private_manifest_path']
            or frozen['validation_protocol'] != {
                'path': metadata['validation_protocol_path'],
                'sha256': metadata['validation_protocol_sha256']}
            or frozen['reserved_manifest_schema'] != {
                'path': metadata['manifest_schema_path'],
                'sha256': metadata['manifest_schema_sha256']}):
        raise ValueError('F400 reserved manifest/protocol/schema identity differs')
    # The unchanged wrapper checks complete comparators, compiler/backend/SDK,
    # all executed dependencies, candidate archives and the scoped byte check.
    identities = wrapper.attest(frozen)
    if toolchain() != frozen['dsp_lab']:
        raise ValueError('DSP Lab runtime differs from freeze')
    candidates = frozen['candidates']
    if (not 1 <= len(candidates) <= 3
            or len({c['candidate_id'] for c in candidates}) != len(candidates)
            or len({c['binary_sha256'] for c in candidates}) != len(candidates)):
        raise ValueError('Require one to three deduplicated exact finalists')
    compiler = study.read_json(common.checked_file(frozen['compiler_attestation']))
    records = [frozen['capture_adapter'], frozen['validation_adapter'],
               *[frozen[name] for name in public_records]]
    amendments = frozen.get('development_amendments', [])
    if not isinstance(amendments, list):
        raise ValueError('Development amendments must be explicit path/hash records')
    records.extend(amendments)
    for candidate in candidates:
        identifier = candidate['candidate_id']
        if Path(identifier).name != identifier or identifier in ('.', '..'):
            raise ValueError('Finalist ID must be a basename')
        binary = common.checked_file({'path': candidate['binary'],
                                      'sha256': candidate['binary_sha256']})
        build = study.read_json(common.checked_file(candidate['build_provenance']))
        definitions = candidate['definitions']
        if (not isinstance(definitions, list) or not definitions
                or any(not isinstance(d, str) for d in definitions)
                or len(set(definitions)) != len(definitions)):
            raise ValueError('Exact finalist build definitions required')
        # F400 SDK Builder records its exact project and command before render.
        project = Path(build['build_argv'][0]).resolve(strict=True)
        expected_argv = [str(project), '--target', 'native', '--toolchain', 'gcc',
                         '--native-toolchain', 'system',
                         *[item for definition in definitions for item in ('--define', definition)]]
        sources = {str(project / 'plugin.json'): sha256(project / 'plugin.json'),
                   **{str(project / 'src' / name): digest
                      for name, digest in bundle_hashes(project / 'src').items()}}
        if (candidate['source_sha256'] != sources
                or build['binary'] != str(binary)
                or build['binary_sha256'] != candidate['binary_sha256']
                or build['definitions'] != definitions or build['build_argv'] != expected_argv
                or build['compiler'] != compiler['compiler_command']
                or build['compiler_path'] != compiler['compiler_path']
                or build['compiler_sha256'] != compiler['compiler_sha256']):
            raise ValueError('Finalist source/build/compiler linkage differs: ' + identifier)
        records.extend([{'path': str(binary), 'sha256': candidate['binary_sha256']},
                        candidate['build_provenance'], candidate['source_archive'],
                        candidate['framework_archive'], candidate['sdk_archive'],
                        *[{'path': path, 'sha256': digest} for path, digest in sources.items()]])
    for entry in records:
        path = str(common.checked_file(entry))
        if path in identities and identities[path] != entry['sha256']:
            raise ValueError('Conflicting frozen artifact identities')
        identities[path] = entry['sha256']
    if bundle_hashes(Path(frozen['reference_path'])) != frozen['reference_sha256']:
        raise ValueError('Licensed reference bundle differs from freeze')
    return identities


def reserved_inputs(frozen):
    """Open reserved data only after attest; bind the sealed ordered schema."""
    private = common.checked_file({'path': frozen['private_manifest_path'],
                                   'sha256': frozen['private_manifest_sha256']})
    reserved = study.read_json(private)
    # Reuse the unchanged validator's schema/class/identity binding.
    entries = reserved['inputs']
    probes = [{'id': f'user-{i:02}', 'prepared_id': entry['id'],
               'class': 'natural' if i < 6 else 'synthetic'} for i, entry in enumerate(entries)]
    identities = [{'path': entry['prepared_path'], 'sha256': entry['prepared_sha256']}
                  for entry in entries]
    labels = common.execution_labels({'inputs': identities, 'probes': probes}, reserved)
    if (any(entry['kind'] != 'dry_vocal' for entry in entries[:6])
            or any(not entry['kind'].startswith('synthetic_') for entry in entries[6:])
            or len({entry['path'] for entry in identities}) != 8
            or len({entry['sha256'] for entry in identities}) != 8):
        raise ValueError('Require six ordered natural inputs followed by two distinct diagnostics')
    inputs = []
    for entry, identity in zip(entries, identities):
        if (not isinstance(entry['id'], str)
                or not Path(identity['path']).is_absolute()
                or type(entry['prepared_frames']) is not int
                or len(identity['sha256']) != 64
                or any(c not in '0123456789abcdef' for c in identity['sha256'])):
            raise ValueError('Prepared input schema differs')
        path = common.checked_file(identity)
        audio = study.read_float32_stereo(path, 48000)
        if len(audio) != entry['prepared_frames']:
            raise ValueError('Prepared input frame count differs')
        inputs.append(path)
    return reserved, inputs, identities, probes, labels


def verify_run(output, summary, entry, frozen, identities, labels, reuse=None):
    """Check all 56 rows plus calibration, archived controls and native readback."""
    common.matrix(summary, labels)
    if (not common.finite_tree(summary['calibration'])
            or summary['case_count'] != 56 or summary['candidate_sha256'] != entry['binary_sha256']
            or summary['reference_sha256'] != frozen['reference_sha256']
            or summary['external_candidate_source_files'] != entry['source_sha256']
            or summary['candidate_build_definitions'] != entry['definitions']
            or summary['user_inputs'] != identities
            or summary['dsp_lab'] != frozen['dsp_lab']):
        raise ValueError('Comparator capture identities differ from freeze')
    if (reuse is None and summary['reference_reuse'] is not None
            or reuse is not None and summary['reference_reuse'] != {
                'run': str(reuse), 'summary_sha256': sha256(reuse / 'summary.json'),
                'original_source': study.read_json(reuse / 'summary.json')['source']}):
        raise ValueError('Comparator reference-reuse provenance differs')
    cases = [('calibration', study.controls(0), output / 'inputs/impulse.wav')]
    cases.extend((row['path'], row['settings'],
                  output / 'inputs' / (row['id'].split('/')[0] + '.wav')) for row in summary['rows'])
    evidence = {}
    for name, settings, input_path in cases:
        case = output / name
        reference = study.validate_reference(case, input_path, 48000, 128, settings,
                                             Path(frozen['reference_path']))
        native = study.read_json(case / 'candidate-manifest.json')
        source = study.read_float32_stereo(input_path, 48000)
        candidate = study.read_float32_stereo(case / 'candidate.wav', 48000)
        audio = study.read_float32_stereo(case / 'reference/output.wav', 48000)
        if (not common.finite_tree(native)
                or native['settings'] != settings or native['plugin_sha256'] != entry['binary_sha256']
                or native['input_sha256'] != sha256(input_path)
                or native['output_sha256'] != sha256(case / 'candidate.wav')
                or native['sample_rate'] != 48000 or native['block_size'] != 128
                or native['frames'] != len(source) or len(candidate) != len(source)
                or len(audio) != len(source) or native['normalization'] != 'none'
                or native['host_latency_compensation'] is not False
                or native['reset'] != 'fresh instance; controls before mains-on'
                or native['dsp_lab'] != frozen['dsp_lab']
                or set(native['readback']) != set(settings)):
            raise ValueError('Native comparator capture policy differs: ' + name)
        for control, lower, upper in PARAMETERS:
            actual = native['readback'][control]
            if (abs(actual['normalized'] - (settings[control] - lower) / (upper - lower)) > 1e-6
                    or abs(actual['units'] - settings[control]) > 1e-4):
                raise ValueError('Native physical control readback differs: ' + name)
        if (native['reported_latency_samples'] != summary['calibration']['reported_latency_samples']['candidate']
                or reference['reported_latency_samples'] != summary['calibration']['reported_latency_samples']['reference']):
            raise ValueError('Reported latency changed within comparator matrix')
        if reuse is not None:
            for filename in ('reference/output.wav', 'reference/manifest.json'):
                if sha256(case / filename) != sha256(reuse / name / filename):
                    raise ValueError('Reference archive changed during reuse: ' + name)
        evidence[name] = {'candidate_manifest_sha256': sha256(case / 'candidate-manifest.json'),
                          'reference_manifest_sha256': sha256(case / 'reference/manifest.json'),
                          'input_sha256': sha256(input_path),
                          'candidate_sha256': sha256(case / 'candidate.wav'),
                          'reference_sha256': sha256(case / 'reference/output.wav')}
    return evidence


def execute(args):
    output, execution_path, report_path = destinations(args)
    seal = record(args.frozen_root)
    frozen = study.read_json(seal['path'])
    before = attest(frozen)
    common.checked_file(seal)
    plan = {'objective': 'One fresh licensed F400 reference campaign and exact original/B088 comparators',
            'frozen_root': seal, 'capture_adapter': record(__file__), 'rate': 48000, 'block': 128,
            'formants': list(common.FORMANTS), 'input_count': 8, 'natural_count': 6,
            'diagnostic_count': 2, 'case_count_per_comparator': 56,
            'additional_neutral_impulse_calibration_per_comparator': 1,
            'reference_capture_campaigns': 1, 'finalist_capture': False,
            'policy': study.POLICY, 'output_root': str(output),
            'execution_manifest': str(execution_path), 'report': str(report_path)}
    if args.plan:
        print(json.dumps(plan, indent=2))
        return plan
    output.mkdir(parents=True, exist_ok=False)
    report = {**plan, 'agent': 95, 'status': 'started', 'completed': False, 'attempts': 1,
              'created_utc': datetime.now(timezone.utc).isoformat(), 'runs': {},
              'before_attestation_count': len(before), 'private_manifest_sha256': PRIVATE_SHA256}
    report_owned = False
    try:
        # The report is owned by this attempt; failures and partial audio survive.
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.touch(exist_ok=False)
        report_owned = True
        write_json(report_path, report)
        reserved, inputs, identities, probes, labels = reserved_inputs(frozen)
        summaries = {}
        for name in ('original', 'B088'):
            entry = frozen['comparators'][name]
            destination = output / name
            reuse = output / 'original' if name == 'B088' else None
            summary = study.run(SimpleNamespace(
                rate=48000, block=128, formants=study.FORMANTS, input=inputs,
                probes=','.join(labels), split='all', plan=False,
                candidate=Path(entry['binary']), reference=Path(frozen['reference_path']),
                reuse_reference=reuse, output=destination,
                candidate_source=[Path(path) for path in entry['source_sha256']],
                candidate_define=entry['definitions']))
            evidence = verify_run(destination, summary, entry, frozen, identities, labels, reuse)
            summary.update(validation_input_metadata={'private_manifest_sha256': PRIVATE_SHA256,
                                                      'classes': labels},
                           frozen_root_sha256=seal['sha256'], capture_adapter_sha256=sha256(__file__),
                           verified_capture_evidence=evidence,
                           source_policy='Complete known-source source-built comparator; scoped development byte agreement is not retroactive old-binary source proof.')
            write_json(destination / 'summary.json', summary)
            summaries[name] = record(destination / 'summary.json')
            report['runs'][name] = {'summary': summaries[name], 'cases': summary['case_count'],
                                   'calibration': summary['calibration'],
                                   'candidate_sha256': summary['candidate_sha256'],
                                   'reference_reuse': summary['reference_reuse'],
                                   'verified_case_and_calibration_count': len(evidence),
                                   'readbacks_matrix_reference_and_files_verified': True}
            for identity in identities:
                common.checked_file(identity)
            write_json(report_path, report)
        for name in ('original', 'B088'):
            summary = study.read_json(common.checked_file(summaries[name]))
            reuse = output / 'original' if name == 'B088' else None
            evidence = verify_run(output / name, summary, frozen['comparators'][name],
                                  frozen, identities, labels, reuse)
            if evidence != summary['verified_capture_evidence']:
                raise ValueError('Captured comparator files changed after verification')
        after = attest(frozen)
        if before != after or record(args.frozen_root) != seal:
            raise ValueError('Frozen artifacts changed during comparator capture')
        common.checked_file({'path': frozen['private_manifest_path'], 'sha256': PRIVATE_SHA256})
        for identity in identities:
            common.checked_file(identity)
        execution = {'frozen_root': seal,
                     'validation_protocol_sha256': frozen['validation_protocol']['sha256'],
                     'private_manifest_sha256': PRIVATE_SHA256, 'inputs': identities, 'probes': probes,
                     'reference_path': frozen['reference_path'], 'comparators': summaries,
                     'candidates': [{'id': c['candidate_id'],
                                     'binary': {'path': c['binary'], 'sha256': c['binary_sha256']},
                                     'sources': [{'path': path, 'sha256': digest}
                                                 for path, digest in c['source_sha256'].items()],
                                     'defines': c['definitions']} for c in frozen['candidates']]}
        common.execution_labels(execution, reserved)
        # No finalist is hosted here. The unchanged wrapper consumes this file.
        execution_path.parent.mkdir(parents=True, exist_ok=True)
        execution_path.touch(exist_ok=False)
        write_json(execution_path, execution)
        report.update(status='completed', completed=True, execution_manifest_identity=record(execution_path),
                      after_attestation_count=len(after), all_attested_unchanged=True,
                      limitations='Reference fidelity measurements only; no finalist validation, listening, sonic identity, MPC or release claim. No retries.')
        write_json(report_path, report)
        return report
    except Exception as error:
        report.update(status='failed', completed=False, error=str(error))
        write_json(output / 'failure.json', {'status': 'failed', 'completed': False, 'error': str(error)})
        if report_owned:
            write_json(report_path, report)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen-root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--execution-manifest', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--plan', action='store_true', help='attest public seal only; never open reserved data or host audio')
    result = execute(parser.parse_args())
    if result.get('completed'):
        print(json.dumps({'status': result['status'], 'report': result['report'],
                          'execution_manifest': result['execution_manifest']}), flush=True)


if __name__ == '__main__':
    main()
