#!/usr/bin/env python3
"""One sealed F500 licensed reference capture, mandatory comparators and S003.

Plugin-specific seal/matrix policy composes the unchanged F400 capture checks,
F300 source attestation, F200 qualification policy, formant_study and DSP Lab.
See docs/FORMANT500_CAPTURE_API.md. No private access occurs during --plan.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.waveform import compare
import formant400_capture as previous
import formant_study as study
import formant200_validation as common
import formant300_validation as wrapper

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'evidence/formant-500'
PRIVATE_SHA256 = '867cdf7ef9ab7372c7f9b6642132e8f2faf1ab85676139330e2c700cbe982467'
F400_SEAL_SHA256 = 'f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f'
record = previous.record
destinations = previous.destinations


def attest_public(frozen, public):
    """Check public protocol bindings only; never resolve the private path.

    public is an explicit directory so synthetic public fixtures work after
    relocation. The production caller always supplies this checkout's PUBLIC.
    """
    files = {'reserved_metadata': 'reserved-metadata.json',
             'reserved_manifest_schema': 'reserved-manifest-schema.json',
             'validation_protocol': 'validation-protocol.md'}
    for name, filename in files.items():
        if common.checked_file(frozen[name]) != (public / filename).resolve(strict=True):
            raise ValueError('F500 public artifact differs: ' + name)
    metadata = study.read_json(public / files['reserved_metadata'])
    if (metadata['schema'] != 'voxshift-f500-reserved-metadata-v1'
            or metadata['private_manifest_sha256'] != PRIVATE_SHA256
            or frozen['private_manifest_sha256'] != PRIVATE_SHA256
            or frozen['private_manifest_path'] != metadata['private_manifest_path']
            or frozen['validation_protocol'] != {
                'path': metadata['validation_protocol_path'],
                'sha256': metadata['validation_protocol_sha256']}
            or frozen['reserved_manifest_schema'] != {
                'path': metadata['manifest_schema_path'],
                'sha256': metadata['manifest_schema_sha256']}):
        raise ValueError('F500 reserved manifest/protocol/schema identity differs')
    return [frozen[name] for name in files]


def compiled_project(entry, compiler, name):
    """Validate the complete compiled plugin.json/src tree and exact SDK argv.

    Source keys are absolute paths; definitions are literal compiler macro
    strings. No fixed source-file count is assumed for the new architecture.
    Returns path/hash records. Missing files propagate; mismatch is ValueError.
    """
    binary = common.checked_file({'path': entry['binary'], 'sha256': entry['binary_sha256']})
    build = study.read_json(common.checked_file(entry['build_provenance']))
    definitions = entry['definitions']
    if (not isinstance(definitions, list) or not definitions
            or any(not isinstance(d, str) for d in definitions)
            or len(set(definitions)) != len(definitions)):
        raise ValueError('Exact build definitions required: ' + name)
    project = Path(build['build_argv'][0]).resolve(strict=True)
    expected_argv = [str(project), '--target', 'native', '--toolchain', 'gcc',
                     '--native-toolchain', 'system',
                     *[item for definition in definitions for item in ('--define', definition)]]
    sources = {str(project / 'plugin.json'): sha256(project / 'plugin.json'),
               **{str(project / 'src' / p): h for p, h in bundle_hashes(project / 'src').items()}}
    if (not (project / 'src').is_dir() or len(sources) < 2
            or entry['source_sha256'] != sources
            or build['binary'] != str(binary) or build['binary_sha256'] != entry['binary_sha256']
            or build['definitions'] != definitions or build['build_argv'] != expected_argv
            or build['compiler'] != compiler['compiler_command']
            or build['compiler_path'] != compiler['compiler_path']
            or build['compiler_sha256'] != compiler['compiler_sha256']):
        raise ValueError('Compiled source/build/compiler linkage differs: ' + name)
    return [{'path': str(binary), 'sha256': entry['binary_sha256']}, entry['build_provenance'],
            entry['source_archive'], entry['framework_archive'], entry['sdk_archive'],
            *[{'path': p, 'sha256': h} for p, h in sources.items()]]


def secondary_linkage(entry, old):
    """Require complete S003 identity from the final F400 source/binary seal."""
    selected = [c for c in old['candidates'] if c['candidate_id'] == 'S003']
    keys = ('binary', 'binary_sha256', 'definitions', 'source_sha256',
            'build_provenance', 'source_archive', 'framework_archive', 'sdk_archive')
    if len(selected) != 1 or any(entry[k] != selected[0][k] for k in keys):
        raise ValueError('S003 differs from final F400 source/binary/build/archive seal')
    compiler = study.read_json(common.checked_file(old['compiler_attestation']))
    records = [old['compiler_attestation'],
               {'path': compiler['compiler_path'], 'sha256': compiler['compiler_sha256']},
               {'path': compiler['backend_path'], 'sha256': compiler['backend_sha256']},
               compiler['sdk_settings']]
    records.extend(compiled_project(entry, compiler, 'secondary S003'))
    return records


def attest_secondary(frozen):
    """Read only already-public historical F400 artifacts, never F500 inputs."""
    if set(frozen['secondary_comparators']) != {'S003'}:
        raise ValueError('Exactly predeclared secondary S003 is required')
    entry = frozen['secondary_comparators']['S003']
    source = common.checked_file(entry['frozen_source'])
    if entry['frozen_source']['sha256'] != F400_SEAL_SHA256:
        raise ValueError('S003 requires the exact final F400 seal')
    return [entry['frozen_source'], *secondary_linkage(entry, study.read_json(source))]


def attest(frozen):
    """Complete public-only seal/runtime preflight before any F500 private read."""
    if frozen.get('status') != 'frozen_before_fresh_validation':
        raise ValueError('Complete source/binary freeze must precede private access')
    if common.checked_file(frozen['capture_adapter']) != Path(__file__).resolve():
        raise ValueError('Capture adapter differs from sealed entry point')
    if (common.checked_file(frozen['validation_adapter']) != Path(common.__file__).resolve()
            or frozen['validation_policy'] != common.policy()
            or common.checked_file(frozen['secondary_validation_adapter']) !=
                Path(__file__).with_name('formant500_validation.py').resolve(strict=True)):
        raise ValueError('Sealed validation adapter/policy differs')
    records = [frozen['capture_adapter'], frozen['validation_adapter'],
               frozen['secondary_validation_adapter'], *attest_public(frozen, PUBLIC)]
    # This unmodified attestation insists on EXACT original/B088 comparators,
    # compiler/backend/SDK linkage, runtime inventory and the scoped byte check.
    identities = wrapper.attest(frozen)
    if toolchain() != frozen['dsp_lab']:
        raise ValueError('DSP Lab runtime differs from freeze')
    candidates = frozen['candidates']
    if (not 1 <= len(candidates) <= 3
            or len({c['candidate_id'] for c in candidates}) != len(candidates)
            or len({c['binary_sha256'] for c in candidates}) != len(candidates)):
        raise ValueError('Require one to three deduplicated exact finalists')
    compiler = study.read_json(common.checked_file(frozen['compiler_attestation']))
    for candidate in candidates:
        name = candidate['candidate_id']
        if not isinstance(name, str) or not name or Path(name).name != name or name in ('.', '..'):
            raise ValueError('Finalist ID must be a basename')
        records.extend(compiled_project(candidate, compiler, name))
    records.extend(attest_secondary(frozen))
    amendments = frozen.get('development_amendments', [])
    if not isinstance(amendments, list):
        raise ValueError('Development amendments must be explicit path/hash records')
    records.extend(amendments)
    for item in records:
        path = str(common.checked_file(item))
        if path in identities and identities[path] != item['sha256']:
            raise ValueError('Conflicting frozen artifact identities')
        identities[path] = item['sha256']
    if bundle_hashes(Path(frozen['reference_path'])) != frozen['reference_sha256']:
        raise ValueError('Licensed reference bundle differs from freeze')
    return identities


def reserved_inputs(frozen):
    """Reuse exact F200/F400 binding, then enforce this public ordered schema."""
    reserved, inputs, identities, probes, labels = previous.reserved_inputs(frozen)
    for i, entry in enumerate(reserved['inputs']):
        frames = 96000 if i < 6 else 192000
        if (entry['id'] != f'reserved-{i + 1:02}' or entry['prepared_frames'] != frames
                or ('duration_seconds' in entry and entry['duration_seconds'] != frames / 48000)):
            raise ValueError('F500 ordered source ID/duration differs from public schema')
    return reserved, inputs, identities, probes, labels


def verify_run(output, summary, entry, frozen, identities, labels, reuse=None):
    """Check all 56 rows plus calibration, exact archives, controls and metrics.

    F400 owns native/archive/readback verification. Shared compare recomputes
    both metric views; a single independently measured neutral offset is fixed
    for the entire matrix. Audio and manifests remain in the caller-owned root.
    """
    output = Path(output)
    if study.read_json(output / 'summary.json') != summary:
        raise ValueError('On-disk study summary differs')
    evidence = previous.verify_run(output, summary, entry, frozen, identities, labels, reuse)
    for i, identity in enumerate(identities):
        prepared = study.read_float32_stereo(common.checked_file(identity), 48000)
        actual = study.read_float32_stereo(output / 'inputs' / f'user-{i:02}.wav', 48000)
        if not np.array_equal(actual, np.pad(prepared, ((12000, 48000), (0, 0)))):
            raise ValueError('Captured input differs from exact prepared samples/preroll/tail')
    calibration = summary['calibration']
    if study.read_json(output / 'calibration/candidate-manifest.json')['program'] != 0:
        raise ValueError('Native initial calibration program differs')
    delays = {}
    for name, path in (('candidate', output / 'calibration/candidate.wav'),
                       ('reference', output / 'calibration/reference/output.wav')):
        audio = study.read_float32_stereo(path, 48000)
        peaks = [int(np.argmax(np.abs(audio[:, ch]))) - 12000 for ch in range(2)]
        if peaks[0] != peaks[1] or np.max(np.abs(audio)) < 1e-6:
            raise ValueError('Independent neutral impulse calibration failed: ' + name)
        delays[name] = peaks[0]
    offset = delays['candidate'] - delays['reference']
    if (calibration['measured_impulse_peak_delay_samples'] != delays
            or calibration['candidate_offset_frames'] != offset
            or study.read_json(output / 'calibration.json') != calibration):
        raise ValueError('Independent calibrated timing differs')
    for row in summary['rows']:
        if row['path'] != row['id']:
            raise ValueError('Case capture path differs from exact ID')
        case = output / row['path']
        ref = study.read_float32_stereo(case / 'reference/output.wav', 48000)
        cand = study.read_float32_stereo(case / 'candidate.wav', 48000)
        native = study.read_json(case / 'candidate-manifest.json')
        if native['program'] != 0:
            raise ValueError('Native initial program differs')
        if (row['raw'] != compare(ref, cand, 48000)
                or row['fixed_delay'] != compare(ref, cand, 48000, offset)):
            raise ValueError('Independent raw/fixed metric readback differs: ' + row['id'])
        if study.read_json(case / 'comparison.json') != row:
            raise ValueError('On-disk case metrics differ: ' + row['id'])
    return evidence


def execute(args):
    """Capture exactly once after public attestation; retain every partial on error."""
    output, execution_path, report_path = destinations(args)
    seal = record(args.frozen_root)
    frozen = study.read_json(seal['path'])
    before = attest(frozen)
    common.checked_file(seal)
    plan = {'objective': 'One fresh licensed F500 reference campaign; exact original/B088 and secondary S003',
            'frozen_root': seal, 'capture_adapter': record(__file__), 'rate': 48000, 'block': 128,
            'formants': list(common.FORMANTS), 'input_count': 8, 'natural_count': 6,
            'diagnostic_count': 2, 'case_count_per_comparator': 56,
            'additional_neutral_impulse_calibration_per_comparator': 1,
            'reference_capture_campaigns': 1, 'capture_order': ['original', 'B088', 'S003'],
            'primary_comparators': ['original', 'B088'], 'secondary_comparators': ['S003'],
            'secondary_affects_qualification_or_ties': False, 'finalist_capture': False,
            'policy': study.POLICY, 'output_root': str(output),
            'execution_manifest': str(execution_path), 'report': str(report_path),
            'audio_retention': 'all input/candidate/reference audio and partial files retained locally',
            'automatic_retry': False}
    if args.plan:
        print(json.dumps(plan, indent=2))
        return plan
    output.mkdir(parents=True, exist_ok=False)
    report = {**plan, 'agent': 95, 'status': 'started', 'completed': False, 'attempts': 1,
              'created_utc': datetime.now(timezone.utc).isoformat(), 'runs': {},
              'before_attestation_count': len(before), 'private_manifest_sha256': PRIVATE_SHA256}
    report_owned = execution_owned = False
    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.touch(exist_ok=False)
        report_owned = True
        write_json(report_path, report)
        reserved, inputs, identities, probes, labels = reserved_inputs(frozen)
        entries = {**frozen['comparators'], **frozen['secondary_comparators']}
        summaries = {}
        for name in ('original', 'B088', 'S003'):
            entry = entries[name]
            destination = output / name
            reuse = None if name == 'original' else output / 'original'
            summary = study.run(SimpleNamespace(
                rate=48000, block=128, formants=study.FORMANTS, input=inputs,
                probes=','.join(labels), split='all', plan=False,
                candidate=Path(entry['binary']), reference=Path(frozen['reference_path']),
                reuse_reference=reuse, output=destination,
                candidate_source=[Path(p) for p in entry['source_sha256']],
                candidate_define=entry['definitions']))
            evidence = verify_run(destination, summary, entry, frozen, identities, labels, reuse)
            summary.update(validation_input_metadata={'private_manifest_sha256': PRIVATE_SHA256,
                                                      'classes': labels},
                           frozen_root_sha256=seal['sha256'], capture_adapter_sha256=sha256(__file__),
                           comparator_role='secondary_only' if name == 'S003' else 'mandatory_primary',
                           verified_capture_evidence=evidence)
            write_json(destination / 'summary.json', summary)
            summaries[name] = record(destination / 'summary.json')
            report['runs'][name] = {'summary': summaries[name], 'cases': 56,
                                   'calibration': summary['calibration'],
                                   'verified_case_and_calibration_count': len(evidence),
                                   'reference_reuse': summary['reference_reuse'],
                                   'candidate_sha256': summary['candidate_sha256']}
            for identity in identities:
                common.checked_file(identity)
            write_json(report_path, report)
        for name in ('original', 'B088', 'S003'):
            summary = study.read_json(common.checked_file(summaries[name]))
            evidence = verify_run(output / name, summary, entries[name], frozen, identities, labels,
                                  None if name == 'original' else output / 'original')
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
                     'reference_path': frozen['reference_path'],
                     'capture_adapter': record(__file__),
                     'secondary_validation_adapter': frozen['secondary_validation_adapter'],
                     'comparators': {n: summaries[n] for n in ('original', 'B088')},
                     'secondary_comparators': {'S003': summaries['S003']},
                     'candidates': [{'id': c['candidate_id'],
                                     'binary': {'path': c['binary'], 'sha256': c['binary_sha256']},
                                     'sources': [{'path': p, 'sha256': h} for p, h in c['source_sha256'].items()],
                                     'defines': c['definitions']} for c in frozen['candidates']]}
        common.execution_labels(execution, reserved)
        execution_path.parent.mkdir(parents=True, exist_ok=True)
        execution_path.touch(exist_ok=False)
        execution_owned = True
        write_json(execution_path, execution)
        report.update(status='completed', completed=True, execution_manifest_identity=record(execution_path),
                      after_attestation_count=len(after), all_attested_unchanged=True,
                      limitations='Reference fidelity only; no finalist/listening/MPC/release verdict. No retries.')
        write_json(report_path, report)
        return report
    except BaseException as error:
        if execution_owned and (execution_path.exists() or execution_path.is_symlink()):
            execution_path.rename(output / 'failed-execution-manifest.json')
        report.update(status='failed', completed=False, error=str(error), error_type=type(error).__name__)
        write_json(output / 'failure.json', report)
        if report_owned:
            write_json(report_path, report)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen-root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--execution-manifest', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--plan', action='store_true', help='public seal only; no private reads, files or hosting')
    result = execute(parser.parse_args())
    if result.get('completed'):
        print(json.dumps({'status': result['status'], 'report': result['report'],
                          'execution_manifest': result['execution_manifest']}), flush=True)


if __name__ == '__main__':
    main()
