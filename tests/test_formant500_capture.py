"""Public-only F500 seal/capture adapters with portable synthetic fixtures."""
import contextlib
import copy
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
import formant500_capture as capture
import formant500_validation as validation
from dsp_lab.provenance import write_json
from run import reference_controls


class FixtureSupport:
    def artifact(self, root, name, content='portable synthetic public fixture'):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        return capture.record(path)

    def project(self, root):
        root = root.resolve()
        manifest = self.artifact(root, 'project/plugin.json', '{}')
        source = self.artifact(root, 'project/src/VoiceEngine.h')
        extra = self.artifact(root, 'project/src/TDPSOLA/Grain.h')
        binary = self.artifact(root, 'project/build/native/voxshift.dylib', 'synthetic binary')
        compiler = self.artifact(root, 'compiler')
        c = {'compiler_command': ['unit-cxx'], 'compiler_path': compiler['path'],
             'compiler_sha256': compiler['sha256'], 'backend_path': compiler['path'],
             'backend_sha256': compiler['sha256'], 'sdk_settings': self.artifact(root, 'SDKSettings.json', '{}')}
        definitions = ['VOXSHIFT_EXPERIMENTAL_FORMANT=5', 'VOXSHIFT_TDPSOLA=1']
        argv = [str(root / 'project'), '--target', 'native', '--toolchain', 'gcc',
                '--native-toolchain', 'system',
                *[item for d in definitions for item in ('--define', d)]]
        build = {'binary': binary['path'], 'binary_sha256': binary['sha256'],
                 'definitions': definitions, 'build_argv': argv, 'compiler': c['compiler_command'],
                 'compiler_path': compiler['path'], 'compiler_sha256': compiler['sha256']}
        write_json(root / 'build.json', build)
        write_json(root / 'compiler.json', c)
        entry = {'candidate_id': 'T-unit', 'binary': binary['path'], 'binary_sha256': binary['sha256'],
                 'definitions': definitions, 'source_sha256': {r['path']: r['sha256'] for r in (manifest, source, extra)},
                 'build_provenance': capture.record(root / 'build.json'),
                 **{k: self.artifact(root, k + '.tar') for k in ('source_archive', 'framework_archive', 'sdk_archive')}}
        return entry, c

    def public(self, root):
        public = root / 'relocated' / 'public'
        schema = self.artifact(public, 'reserved-manifest-schema.json', '{}')
        protocol = self.artifact(public, 'validation-protocol.md')
        metadata = {'schema': 'voxshift-f500-reserved-metadata-v1',
                    'private_manifest_path': str(root / 'do-not-open-private.json'),
                    'private_manifest_sha256': capture.PRIVATE_SHA256,
                    'validation_protocol_path': protocol['path'], 'validation_protocol_sha256': protocol['sha256'],
                    'manifest_schema_path': schema['path'], 'manifest_schema_sha256': schema['sha256']}
        write_json(public / 'reserved-metadata.json', metadata)
        frozen = {'private_manifest_path': metadata['private_manifest_path'],
                  'private_manifest_sha256': capture.PRIVATE_SHA256,
                  'reserved_metadata': capture.record(public / 'reserved-metadata.json'),
                  'reserved_manifest_schema': schema, 'validation_protocol': protocol}
        return public, frozen

    def arguments(self, root, **changes):
        args = {'frozen_root': root / 'seal.json', 'output_root': root / 'capture',
                'execution_manifest': root / 'execution.json', 'report': root / 'report.json', 'plan': False}
        return SimpleNamespace(**{**args, **changes})


class PublicFixtures(FixtureSupport, unittest.TestCase):
    def test_public_fixture_is_self_contained_after_relocation(self):
        with tempfile.TemporaryDirectory() as directory:
            public, frozen = self.public(Path(directory).resolve())
            with patch.object(capture, 'reserved_inputs') as private, patch.object(capture.study, 'run') as host:
                self.assertEqual(len(capture.attest_public(frozen, public)), 3)
            private.assert_not_called()
            host.assert_not_called()
            self.assertFalse(Path(frozen['private_manifest_path']).exists())
            metadata = capture.study.read_json(public / 'reserved-metadata.json')
            metadata['manifest_schema_path'] = '/acquisition-machine/wrong.json'
            write_json(public / 'reserved-metadata.json', metadata)
            frozen['reserved_metadata'] = capture.record(public / 'reserved-metadata.json')
            with self.assertRaisesRegex(ValueError, 'manifest/protocol/schema identity'):
                capture.attest_public(frozen, public)

    def test_complete_variable_source_tree_and_build_linkage(self):
        with tempfile.TemporaryDirectory() as directory:
            entry, compiler = self.project(Path(directory))
            records = capture.compiled_project(entry, compiler, 'T-unit')
            self.assertTrue(records)
            omitted = copy.deepcopy(entry)
            omitted['source_sha256'].pop(next(p for p in omitted['source_sha256'] if p.endswith('Grain.h')))
            with self.assertRaisesRegex(ValueError, 'source/build/compiler linkage'):
                capture.compiled_project(omitted, compiler, 'T-unit')
            omitted = copy.deepcopy(entry)
            omitted['source_sha256'].pop(next(p for p in omitted['source_sha256'] if p.endswith('plugin.json')))
            with self.assertRaises(ValueError):
                capture.compiled_project(omitted, compiler, 'T-unit')
            Path(entry['source_archive']['path']).write_text('mutated archive')
            with self.assertRaises(ValueError):
                for record in capture.compiled_project(entry, compiler, 'T-unit'):
                    capture.common.checked_file(record)

    def test_secondary_is_exact_final_f400_source_build_compiler_archives(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry, compiler = self.project(root)
            entry['candidate_id'] = 'S003'
            old = {'candidates': [copy.deepcopy(entry)], 'compiler_attestation': capture.record(root / 'compiler.json')}
            self.assertTrue(capture.secondary_linkage(entry, old))
            for key in ('binary_sha256', 'definitions', 'source_sha256', 'build_provenance',
                        'source_archive', 'framework_archive', 'sdk_archive'):
                changed = copy.deepcopy(entry)
                changed[key] = 'changed declaration'
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'final F400'):
                    capture.secondary_linkage(changed, old)
            frozen = {'secondary_comparators': {'S003': {**entry, 'frozen_source': capture.record(root / 'compiler.json')}}}
            with self.assertRaisesRegex(ValueError, 'exact final F400'):
                capture.attest_secondary(frozen)

    def test_existing_or_dangling_destinations_fail_before_seal_read(self):
        for name in ('output_root', 'execution_manifest', 'report'):
            for dangling in (False, True):
                with self.subTest(name=name, dangling=dangling), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    args = self.arguments(root)
                    path = getattr(args, name)
                    if dangling:
                        path.symlink_to(root / 'absent')
                    else:
                        path.write_text('preserve')
                    with patch.object(capture.study, 'read_json') as read, self.assertRaises(FileExistsError):
                        capture.execute(args)
                    read.assert_not_called()
                    self.assertTrue(path.is_symlink() if dangling else path.read_text() == 'preserve')

    def test_overlapping_destinations_fail_before_seal_read(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args = self.arguments(root, report=root / 'capture' / 'report.json')
            with patch.object(capture.study, 'read_json') as read, self.assertRaises(ValueError):
                capture.execute(args)
            read.assert_not_called()

    def test_unsealed_or_wrong_self_blocks_private_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wrong = self.artifact(root, 'wrong.py')
            for frozen in ({'status': 'incomplete'},
                           {'status': 'frozen_before_fresh_validation', 'capture_adapter': wrong}):
                write_json(root / 'seal.json', frozen)
                with patch.object(capture.wrapper, 'attest') as attest, \
                        patch.object(capture, 'reserved_inputs') as private, \
                        patch.object(capture.study, 'run') as host, self.assertRaises(ValueError):
                    capture.execute(self.arguments(root))
                attest.assert_not_called()
                private.assert_not_called()
                host.assert_not_called()
                self.assertFalse((root / 'capture').exists())

    def test_plan_never_opens_private_data_builds_or_hosts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_json(root / 'seal.json', {'status': 'synthetic public seal'})
            with patch.object(capture, 'attest', return_value={'public': 'checked'}), \
                    patch.object(capture, 'reserved_inputs') as private, \
                    patch.object(capture.study, 'run') as host, contextlib.redirect_stdout(io.StringIO()):
                result = capture.execute(self.arguments(root, plan=True))
            self.assertEqual(result['capture_order'], ['original', 'B088', 'S003'])
            self.assertEqual(result['case_count_per_comparator'], 56)
            self.assertEqual(result['additional_neutral_impulse_calibration_per_comparator'], 1)
            self.assertEqual(result['reference_capture_campaigns'], 1)
            self.assertFalse(result['secondary_affects_qualification_or_ties'])
            private.assert_not_called()
            host.assert_not_called()
            self.assertEqual([p.name for p in root.iterdir()], ['seal.json'])

    def test_partial_capture_and_keyboard_interrupt_remain_without_retry(self):
        for error in (RuntimeError('synthetic host failure'), KeyboardInterrupt()):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                write_json(root / 'seal.json', {'comparators': {'original': {'binary': 'public-fixture',
                           'source_sha256': {}, 'definitions': ['TEST=1']}},
                           'secondary_comparators': {}, 'reference_path': 'public-reference'})
                def fail(args):
                    args.output.mkdir()
                    (args.output / 'partial.wav').write_bytes(b'public synthetic partial')
                    raise error
                with patch.object(capture, 'attest', return_value={}), \
                        patch.object(capture, 'reserved_inputs', return_value=({}, [], [], [], {'user-00': 'natural'})), \
                        patch.object(capture.study, 'run', side_effect=fail) as host, self.assertRaises(type(error)):
                    capture.execute(self.arguments(root))
                self.assertEqual(host.call_count, 1)
                self.assertEqual((root / 'capture/original/partial.wav').read_bytes(), b'public synthetic partial')
                self.assertTrue((root / 'capture/failure.json').exists())
                self.assertFalse((root / 'execution.json').exists())
                self.assertFalse(capture.study.read_json(root / 'report.json')['completed'])


class SecondaryPolicyTests(unittest.TestCase):
    def summary(self, residual, spectral):
        return {'rate': 48000, 'block': 128, 'rows': [
            {'id': f'user-{i:02}/' + capture.study.case_name(f),
             'settings': capture.study.controls(f),
             'reference_settings': reference_controls(capture.study.controls(f)),
             **{view: {'residual_rms_dbfs': residual, 'spectral_magnitude_rmse_db': spectral}
                for view in capture.common.VIEWS}}
            for i in range(8) for f in capture.common.FORMANTS]}

    def labels(self):
        return {f'user-{i:02}': 'natural' if i < 6 else 'synthetic' for i in range(8)}

    def test_secondary_full_components_and_36_case_guards(self):
        candidate = self.summary(-5, -2)
        baseline = self.summary(-6, -4)
        result = validation.secondary_assess(candidate, baseline, self.labels())
        self.assertEqual(result['case_count'], 56)
        primary = result['aggregate']['fixed_delay']['natural']['shifted']
        self.assertEqual(primary['case_count'], 36)
        self.assertEqual(primary['mean_change_db'], {'residual_rms_dbfs': 1, 'spectral_magnitude_rmse_db': 2})
        self.assertEqual(len(result['rows']), 56)
        self.assertEqual(result['primary_weight'], 0)
        self.assertFalse(result['affects_qualification_or_ties'])
        self.assertFalse(result['descriptive_natural_shifted_guards']['every_component_at_most_1db'])

    def test_secondary_cannot_change_primary_qualification_or_ties(self):
        labels = self.labels()
        primary = {'original': self.summary(-4, -1), 'B088': self.summary(-3, 0)}
        candidate = self.summary(-5, -2)
        result = capture.common.assess(candidate, primary, labels)
        result['id'] = 'T-unit'
        before = copy.deepcopy(result['engineering_assessment'])
        order = capture.common.assessment_order([result])
        result['secondary_comparators'] = {'S003': validation.secondary_assess(candidate, self.summary(-30, -30), labels)}
        self.assertTrue(result['engineering_assessment']['meets_criteria'])
        self.assertEqual(result['engineering_assessment'], before)
        self.assertEqual(capture.common.assessment_order([result]), order)
        self.assertEqual(order['eligible_order'], ['T-unit'])

    def test_primary_strict_zero_and_component_guard_unchanged(self):
        labels = self.labels()
        baseline = self.summary(-5, -2)
        self.assertFalse(capture.common.assess(baseline, {'original': baseline, 'B088': baseline}, labels)
                         ['engineering_assessment']['meets_criteria'])
        candidate = self.summary(-6, -3)
        candidate['rows'][0]['fixed_delay']['residual_rms_dbfs'] = -3.999
        result = capture.common.assess(candidate, {'original': baseline, 'B088': baseline}, labels)
        self.assertFalse(result['engineering_assessment']['meets_criteria'])

    def test_final_case_missing_or_nonfinite_blocks_secondary(self):
        for change in ('missing', 'nonfinite'):
            candidate = self.summary(-5, -2)
            if change == 'missing':
                candidate['rows'].pop()
            else:
                candidate['rows'][-1]['fixed_delay']['spectral_magnitude_rmse_db'] = float('nan')
            with self.subTest(change=change), self.assertRaises(ValueError):
                validation.secondary_assess(candidate, self.summary(-4, -1), self.labels())

    def test_validation_guards_all_reports_before_manifest_access(self):
        for suffix in ('report.json', 'report-primary.json', 'report-primary-core.json'):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / suffix).write_text('preserve')
                args = SimpleNamespace(manifest=root / 'absent.json', output_root=root / 'output', report=root / 'report.json')
                with patch.object(validation.study, 'read_json') as read, self.assertRaises(FileExistsError):
                    validation.execute(args)
                read.assert_not_called()
                self.assertEqual((root / suffix).read_text(), 'preserve')


class CampaignFixture(FixtureSupport):
    def campaign(self, root):
        root = root.resolve()
        private_fixture = root / 'synthetic-public-manifest.json'
        entries = []
        identities = []
        probes = []
        for i in range(8):
            identity = self.artifact(root, f'public-input-{i}.txt', f'synthetic input {i}')
            identities.append(identity)
            entries.append({'id': f'reserved-{i + 1:02}', 'kind': 'dry_vocal' if i < 6 else f'synthetic_{i}',
                            'prepared_path': identity['path'], 'prepared_sha256': identity['sha256'],
                            'prepared_frames': 96000 if i < 6 else 192000})
            probes.append({'id': f'user-{i:02}', 'prepared_id': entries[-1]['id'],
                           'class': 'natural' if i < 6 else 'synthetic'})
        reserved = {'input_count': 8, 'sample_rate_hz': 48000, 'dtype': 'float32', 'channels': 2, 'inputs': entries}
        write_json(private_fixture, reserved)
        comparator = {}
        for name in ('original', 'B088', 'S003'):
            binary = self.artifact(root, name + '/binary', name + ' synthetic native')
            comparator[name] = {'binary': binary['path'], 'binary_sha256': binary['sha256'],
                                'source_sha256': {}, 'definitions': ['UNIT=1']}
        candidate = {**comparator['B088'], 'candidate_id': 'T-unit'}
        frozen = {'comparators': {n: comparator[n] for n in ('original', 'B088')},
                  'secondary_comparators': {'S003': comparator['S003']}, 'candidates': [candidate],
                  'reference_path': str(root / 'public-reference'),
                  'private_manifest_path': str(private_fixture), 'private_manifest_sha256': capture.PRIVATE_SHA256,
                  'capture_adapter': capture.record(capture.__file__),
                  'secondary_validation_adapter': capture.record(validation.__file__),
                  'validation_protocol': self.artifact(root, 'public-protocol.md')}
        write_json(root / 'seal.json', frozen)
        labels = {p['id']: p['class'] for p in probes}
        return frozen, (reserved, [Path(r['path']) for r in identities], identities, probes, labels)


class CaptureExecutionTests(CampaignFixture, unittest.TestCase):
    def execute_campaign(self, root, *, late_failure=False, publish_failure=False):
        frozen, prepared = self.campaign(root)
        checked = capture.common.checked_file
        def checked_fixture(record):
            if record == {'path': frozen['private_manifest_path'], 'sha256': capture.PRIVATE_SHA256}:
                return Path(frozen['private_manifest_path'])
            return checked(record)
        calls = []
        def host(args):
            calls.append(args)
            args.output.mkdir()
            (args.output / 'retained.wav').write_bytes(b'synthetic local audio')
            (args.output / '.unanticipated-partial').write_text('retain')
            summary = {'case_count': 56, 'calibration': {'candidate_offset_frames': 0},
                       'candidate_sha256': capture.record(args.candidate)['sha256'],
                       'reference_reuse': str(args.reuse_reference) if args.reuse_reference else None}
            write_json(args.output / 'summary.json', summary)
            return summary
        evidence = {str(i): {'checked': True} for i in range(57)}
        real_write = capture.write_json
        failed_publish = False
        def write(path, data):
            nonlocal failed_publish
            if publish_failure and Path(path) == root / 'report.json' and data.get('completed') and not failed_publish:
                failed_publish = True
                raise OSError('synthetic final report write failure')
            return real_write(path, data)
        with patch.object(capture, 'attest', side_effect=[{'public': 'before'},
                          {'public': 'changed' if late_failure else 'before'}]), \
                patch.object(capture, 'reserved_inputs', return_value=prepared), \
                patch.object(capture.common, 'checked_file', side_effect=checked_fixture), \
                patch.object(capture.study, 'run', side_effect=host), \
                patch.object(capture, 'verify_run', return_value=evidence) as verify, \
                patch.object(capture, 'write_json', side_effect=write):
            try:
                result = capture.execute(self.arguments(root))
            except BaseException as error:
                error.fixture_calls = calls
                raise
        return result, calls, verify.call_count

    def test_complete_capture_uses_one_reference_archive_and_keeps_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            report, calls, verify_count = self.execute_campaign(root)
            self.assertTrue(report['completed'])
            self.assertEqual([a.output.name for a in calls], ['original', 'B088', 'S003'])
            self.assertEqual([a.reuse_reference for a in calls], [None, root / 'capture/original', root / 'capture/original'])
            self.assertEqual(verify_count, 6)
            self.assertTrue(all(r['verified_case_and_calibration_count'] == 57 for r in report['runs'].values()))
            execution = capture.study.read_json(root / 'execution.json')
            self.assertEqual(set(execution['comparators']), {'original', 'B088'})
            self.assertEqual(set(execution['secondary_comparators']), {'S003'})
            self.assertEqual(len(list((root / 'capture').rglob('retained.wav'))), 3)

    def test_late_attestation_and_publish_failure_preserve_all_three_runs(self):
        for kind in ('attestation', 'publish'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                with self.assertRaises((ValueError, OSError)) as caught:
                    self.execute_campaign(root, late_failure=kind == 'attestation', publish_failure=kind == 'publish')
                self.assertEqual(len(caught.exception.fixture_calls), 3)
                self.assertEqual(len(list((root / 'capture').rglob('retained.wav'))), 3)
                self.assertEqual(len(list((root / 'capture').rglob('.unanticipated-partial'))), 3)
                self.assertFalse((root / 'execution.json').exists())
                self.assertFalse(capture.study.read_json(root / 'report.json')['completed'])
                self.assertEqual((root / 'capture/failed-execution-manifest.json').exists(), kind == 'publish')


class IndependentAudioReadback(FixtureSupport, unittest.TestCase):
    def audio_fixture(self, root):
        import numpy as np
        from scipy.io import wavfile
        from candidate_host import PARAMETERS
        from dsp_lab.provenance import sha256, toolchain
        from dsp_lab.waveform import compare
        output = root / 'relocated public audio'
        (output / 'inputs').mkdir(parents=True)
        binary = self.artifact(root, 'synthetic-native-binary')
        identities = []
        padded = {}
        for i in range(8):
            source = np.random.default_rng(40 + i).normal(0, .01, (64, 2)).astype('float32')
            path = root / f'public-prepared-{i}.wav'
            wavfile.write(path, 48000, source)
            identities.append(capture.record(path))
            padded[i] = np.pad(source, ((12000, 48000), (0, 0)))
            wavfile.write(output / 'inputs' / f'user-{i:02}.wav', 48000, padded[i])
        impulse = np.zeros((96000, 2), dtype='float32')
        impulse[12000] = .25
        wavfile.write(output / 'inputs/impulse.wav', 48000, impulse)
        calibration = {'candidate_offset_frames': 0,
                       'measured_impulse_peak_delay_samples': {'candidate': 3, 'reference': 3},
                       'reported_latency_samples': {'candidate': 0, 'reference': 0}}
        write_json(output / 'calibration.json', calibration)
        def pair(name, settings, input_path, ref, cand):
            case = output / name
            (case / 'reference').mkdir(parents=True)
            wavfile.write(case / 'reference/output.wav', 48000, ref)
            wavfile.write(case / 'candidate.wav', 48000, cand)
            write_json(case / 'reference/manifest.json', {'readback': reference_controls(settings), 'reported_latency_samples': 0})
            write_json(case / 'candidate-manifest.json', {
                'settings': settings, 'plugin_sha256': binary['sha256'], 'sample_rate': 48000,
                'block_size': 128, 'frames': len(cand), 'program': 0, 'normalization': 'none',
                'reported_latency_samples': 0, 'host_latency_compensation': False,
                'reset': 'fresh instance; controls before mains-on', 'dsp_lab': toolchain(),
                'input_sha256': sha256(input_path), 'output_sha256': sha256(case / 'candidate.wav'),
                'readback': {name: {'units': settings[name], 'normalized': (settings[name] - lo) / (hi - lo)}
                             for name, lo, hi in PARAMETERS}})
        delayed = np.roll(impulse, 3, axis=0)
        pair('calibration', capture.study.controls(0), output / 'inputs/impulse.wav', delayed, delayed * .9)
        rows = []
        for i in range(8):
            ref, cand = padded[i] * .8, padded[i] * .75
            metrics = compare(ref, cand, 48000)
            for f in capture.common.FORMANTS:
                name = f'user-{i:02}/' + capture.study.case_name(f)
                settings = capture.study.controls(f)
                pair(name, settings, output / 'inputs' / f'user-{i:02}.wav', ref, cand)
                row = {'id': name, 'path': name, 'settings': settings,
                       'reference_settings': reference_controls(settings), 'raw': metrics, 'fixed_delay': metrics}
                rows.append(row)
                write_json(output / name / 'comparison.json', row)
        entry = {'binary_sha256': binary['sha256'], 'source_sha256': {}, 'definitions': ['UNIT=1']}
        frozen = {'reference_path': str(root / 'synthetic-reference'), 'reference_sha256': {}, 'dsp_lab': toolchain()}
        labels = {f'user-{i:02}': 'natural' if i < 6 else 'synthetic' for i in range(8)}
        summary = {'rate': 48000, 'block': 128, 'case_count': 56, 'rows': rows, 'calibration': calibration,
                   'candidate_sha256': binary['sha256'], 'reference_sha256': {}, 'external_candidate_source_files': {},
                   'candidate_build_definitions': ['UNIT=1'], 'user_inputs': identities, 'dsp_lab': toolchain(),
                   'reference_reuse': None}
        write_json(output / 'summary.json', summary)
        return output, summary, entry, frozen, identities, labels

    def test_all_57_independent_reads_and_final_case_metric_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            output, summary, entry, frozen, identities, labels = self.audio_fixture(Path(directory).resolve())
            def reference(case, *args):
                return capture.study.read_json(case / 'reference/manifest.json')
            with patch.object(capture.study, 'validate_reference', side_effect=reference):
                evidence = capture.verify_run(output, summary, entry, frozen, identities, labels)
                self.assertEqual(len(evidence), 57)
                # Rehashing both records must not bypass independent measurement.
                summary['rows'][-1]['fixed_delay'] = {**summary['rows'][-1]['fixed_delay'], 'residual_rms_dbfs': -90}
                write_json(output / summary['rows'][-1]['path'] / 'comparison.json', summary['rows'][-1])
                write_json(output / 'summary.json', summary)
                with self.assertRaisesRegex(ValueError, 'Independent raw/fixed metric readback'):
                    capture.verify_run(output, summary, entry, frozen, identities, labels)

    def test_calibration_and_exact_padded_input_policy(self):
        import numpy as np
        from scipy.io import wavfile
        with tempfile.TemporaryDirectory() as directory:
            output, summary, entry, frozen, identities, labels = self.audio_fixture(Path(directory).resolve())
            def reference(case, *args):
                return capture.study.read_json(case / 'reference/manifest.json')
            with patch.object(capture.study, 'validate_reference', side_effect=reference):
                summary['calibration']['candidate_offset_frames'] = 1
                write_json(output / 'calibration.json', summary['calibration'])
                write_json(output / 'summary.json', summary)
                with self.assertRaisesRegex(ValueError, 'Independent calibrated timing'):
                    capture.verify_run(output, summary, entry, frozen, identities, labels)
                summary['calibration']['candidate_offset_frames'] = 0
                write_json(output / 'calibration.json', summary['calibration'])
                write_json(output / 'summary.json', summary)
                # A different prepared file can be rehashed, but cannot match
                # the retained exact padded input from the captured campaign.
                altered = np.zeros((64, 2), dtype='float32')
                wavfile.write(Path(identities[-1]['path']), 48000, altered)
                identities[-1].update(capture.record(identities[-1]['path']))
                write_json(output / 'summary.json', summary)
                with self.assertRaisesRegex(ValueError, 'exact prepared samples/preroll/tail'):
                    capture.verify_run(output, summary, entry, frozen, identities, labels)


class ValidationExecutionTests(CampaignFixture, unittest.TestCase):
    def execute_validation(self, root, late_failure=False):
        frozen, prepared = self.campaign(root)
        reserved, inputs, identities, probes, labels = prepared
        frozen['secondary_comparators']['S003']['frozen_source'] = self.artifact(root, 'public-F400-seal.json', '{}')
        write_json(root / 'seal.json', frozen)
        case = SecondaryPolicyTests()
        summaries = {}
        evidence = {'calibration': {'checked': True}}
        evidence.update({str(i): {'checked': True} for i in range(56)})
        for name in ('original', 'B088', 'S003'):
            path = root / 'comparators' / name / 'summary.json'
            summary = case.summary(-4 if name != 'S003' else -30, -1 if name != 'S003' else -30)
            summary['verified_capture_evidence'] = evidence
            write_json(path, summary)
            summaries[name] = capture.record(path)
        manifest = {'frozen_root': capture.record(root / 'seal.json'), 'capture_adapter': frozen['capture_adapter'],
                    'secondary_validation_adapter': frozen['secondary_validation_adapter'],
                    'reference_path': frozen['reference_path'], 'inputs': identities, 'probes': probes,
                    'private_manifest_sha256': capture.PRIVATE_SHA256,
                    'validation_protocol_sha256': frozen['validation_protocol']['sha256'],
                    'comparators': {n: summaries[n] for n in ('original', 'B088')},
                    'secondary_comparators': {'S003': summaries['S003']}}
        write_json(root / 'execution.json', manifest)
        checked = capture.common.checked_file
        def check(record):
            if record == {'path': frozen['private_manifest_path'], 'sha256': capture.PRIVATE_SHA256}:
                return Path(frozen['private_manifest_path'])
            return checked(record)
        def primary(args):
            args.output_root.mkdir()
            candidate_root = args.output_root / 'T-unit'
            candidate_root.mkdir()
            (candidate_root / 'retained.wav').write_bytes(b'synthetic public finalist output')
            summary = case.summary(-5, -2)
            write_json(candidate_root / 'summary.json', summary)
            result = capture.common.assess(summary, {n: case.summary(-4, -1) for n in ('original', 'B088')}, labels)
            result['id'] = 'T-unit'
            report = {'completed': True, 'candidates': [result],
                      'descriptive_assessment_order': capture.common.assessment_order([result])}
            write_json(args.report, report)
            return report
        with patch.object(capture, 'attest', side_effect=[{'runtime': 'before'},
                          {'runtime': 'changed' if late_failure else 'before'}]), \
                patch.object(capture, 'reserved_inputs', return_value=prepared), \
                patch.object(capture.common, 'checked_file', side_effect=check), \
                patch.object(capture, 'verify_run', return_value=evidence) as verify, \
                patch.object(validation.wrapper, 'execute', side_effect=primary) as primary_runner:
            try:
                report = validation.execute(SimpleNamespace(manifest=root / 'execution.json',
                          output_root=root / 'finalists', report=root / 'validation.json'))
            except BaseException as error:
                error.primary_calls = primary_runner.call_count
                raise
        return report, primary_runner.call_count, verify.call_count

    def test_complete_validation_adds_secondary_after_unchanged_primary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            report, primary_calls, verify_calls = self.execute_validation(root)
            self.assertTrue(report['completed'])
            self.assertEqual(primary_calls, 1)
            self.assertEqual(verify_calls, 7)
            candidate = report['candidates'][0]
            self.assertTrue(candidate['engineering_assessment']['meets_criteria'])
            self.assertFalse(candidate['secondary_comparators']['S003']['descriptive_natural_shifted_guards']
                             ['both_component_means_below_zero'])
            self.assertEqual(report['descriptive_assessment_order']['eligible_order'], ['T-unit'])
            self.assertFalse(report['secondary_affects_qualification_or_ties'])
            self.assertEqual(set(report['secondary_comparators']), {'S003'})

    def test_late_validation_failure_keeps_primary_report_and_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            with self.assertRaisesRegex(ValueError, 'Frozen artifacts changed') as caught:
                self.execute_validation(root, late_failure=True)
            self.assertEqual(caught.exception.primary_calls, 1)
            self.assertEqual((root / 'finalists/T-unit/retained.wav').read_bytes(), b'synthetic public finalist output')
            self.assertTrue(capture.study.read_json(root / 'validation-primary.json')['completed'])
            self.assertFalse(capture.study.read_json(root / 'validation.json')['completed'])
            self.assertTrue((root / 'finalists/f500-failure.json').exists())


if __name__ == '__main__':
    unittest.main()
