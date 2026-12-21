"""F400 capture access guards; no reserved inputs or plugin hosting."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
import formant400_capture as capture
from dsp_lab.provenance import bundle_hashes, write_json


class CaptureAccessTests(unittest.TestCase):
    def arguments(self, root, **changes):
        values = dict(frozen_root=root / 'seal.json', output_root=root / 'capture',
                      execution_manifest=root / 'execution.json', report=root / 'report.json', plan=False)
        return SimpleNamespace(**{**values, **changes})

    def public_fixture(self, root):
        root = root.resolve()
        def artifact(name, text='synthetic guard fixture'):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            return capture.record(path)
        compiler = artifact('compiler')
        compiler_data = {'compiler_command': ['unit-cxx'], 'compiler_path': compiler['path'],
                         'compiler_sha256': compiler['sha256']}
        compiler_path = root / 'compiler.json'
        write_json(compiler_path, compiler_data)
        project = root / 'project'
        manifest = artifact('project/plugin.json', '{}')
        source = artifact('project/src/VoiceEngine.h')
        binary = artifact('project/build/native/voxshift.dylib')
        definitions = ['VOXSHIFT_EXPERIMENTAL_FORMANT=2']
        build = {'binary': binary['path'], 'binary_sha256': binary['sha256'],
                 'definitions': definitions,
                 'build_argv': [str(project), '--target', 'native', '--toolchain', 'gcc',
                                '--native-toolchain', 'system', '--define', definitions[0]],
                 'compiler': compiler_data['compiler_command'], 'compiler_path': compiler['path'],
                 'compiler_sha256': compiler['sha256']}
        write_json(root / 'build.json', build)
        candidate = {'candidate_id': 'S-unit', 'binary': binary['path'],
                     'binary_sha256': binary['sha256'], 'definitions': definitions,
                     'source_sha256': {manifest['path']: manifest['sha256'], source['path']: source['sha256']},
                     'build_provenance': capture.record(root / 'build.json'),
                     **{name: artifact(name) for name in
                        ('source_archive', 'framework_archive', 'sdk_archive')}}
        reference = Path(artifact('reference.bundle')['path'])
        # This is a synthetic public seal, independent of acquisition-machine
        # paths embedded in the real F400 reservation metadata.
        public = root / 'public'
        schema = artifact('public/reserved-manifest-schema.json', '{}')
        protocol = artifact('public/validation-protocol.md')
        artifact('public/PROTOCOL.md')
        metadata = {
            'schema': 'voxshift-f400-reserved-metadata-v1',
            'private_manifest_path': str(root / 'private-must-remain-unopened.json'),
            'private_manifest_sha256': capture.PRIVATE_SHA256,
            'validation_protocol_path': protocol['path'],
            'validation_protocol_sha256': protocol['sha256'],
            'manifest_schema_path': schema['path'],
            'manifest_schema_sha256': schema['sha256'],
        }
        write_json(public / 'reserved-metadata.json', metadata)
        public_patch = patch.object(capture, 'PUBLIC', public)
        public_patch.start()
        self.addCleanup(public_patch.stop)
        frozen = {'status': 'frozen_before_fresh_validation',
                  'capture_adapter': capture.record(capture.__file__),
                  'validation_adapter': capture.record(capture.common.__file__),
                  'validation_policy': capture.common.policy(),
                  'private_manifest_path': metadata['private_manifest_path'],
                  'private_manifest_sha256': metadata['private_manifest_sha256'],
                  'compiler_attestation': capture.record(compiler_path), 'candidates': [candidate],
                  'dsp_lab': capture.toolchain(), 'reference_path': str(reference),
                  'reference_sha256': bundle_hashes(reference),
                  'development_amendments': [artifact('amendment.md')]}
        for name, filename in (('reserved_metadata', 'reserved-metadata.json'),
                               ('reserved_manifest_schema', 'reserved-manifest-schema.json'),
                               ('experiment_protocol', 'PROTOCOL.md'),
                               ('validation_protocol', 'validation-protocol.md')):
            frozen[name] = capture.record(capture.PUBLIC / filename)
        return frozen

    def test_existing_destinations_preserve_bytes_before_seal_access(self):
        for name in ('output_root', 'execution_manifest', 'report'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                args = self.arguments(root)
                path = getattr(args, name)
                path.write_text('preserve existing output')
                with patch.object(capture.study, 'read_json') as read, self.assertRaises(FileExistsError):
                    capture.execute(args)
                read.assert_not_called()
                self.assertEqual(path.read_text(), 'preserve existing output')

    def test_unsealed_status_blocks_attestation_private_access_and_hosting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_json(root / 'seal.json', {'status': 'incomplete'})
            with patch.object(capture.wrapper, 'attest') as attest, \
                    patch.object(capture, 'reserved_inputs') as private, \
                    patch.object(capture.study, 'run') as host, self.assertRaises(ValueError):
                capture.execute(self.arguments(root))
            attest.assert_not_called()
            private.assert_not_called()
            host.assert_not_called()
            self.assertEqual([p.name for p in root.iterdir()], ['seal.json'])

    def test_changed_self_identity_blocks_access_before_shared_attestation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fake_adapter = root / 'fake.py'
            fake_adapter.write_text('not the capture adapter')
            write_json(root / 'seal.json', {'status': 'frozen_before_fresh_validation',
                                           'capture_adapter': capture.record(fake_adapter)})
            with patch.object(capture.wrapper, 'attest') as attest, \
                    patch.object(capture, 'reserved_inputs') as private, self.assertRaises(ValueError):
                capture.execute(self.arguments(root))
            attest.assert_not_called()
            private.assert_not_called()

    def test_complete_candidate_and_optional_amendment_are_hash_guarded(self):
        with tempfile.TemporaryDirectory() as directory:
            frozen = self.public_fixture(Path(directory))
            with patch.object(capture.wrapper, 'attest', return_value={}), \
                    patch.object(capture, 'reserved_inputs') as private:
                self.assertTrue(capture.attest(frozen))
                private.assert_not_called()
                metadata_path = Path(frozen['reserved_metadata']['path'])
                metadata = capture.study.read_json(metadata_path)
                for field in ('validation_protocol_path', 'manifest_schema_path'):
                    with self.subTest(changed_binding=field):
                        write_json(metadata_path, {**metadata, field: str(Path(directory) / 'wrong-artifact')})
                        frozen['reserved_metadata'] = capture.record(metadata_path)
                        with self.assertRaisesRegex(ValueError, 'reserved manifest/protocol/schema identity differs'):
                            capture.attest(frozen)
                write_json(metadata_path, metadata)
                frozen['reserved_metadata'] = capture.record(metadata_path)
                amendment = Path(frozen['development_amendments'][0]['path'])
                amendment.write_text('changed after declaration')
                with self.assertRaises(ValueError):
                    capture.attest(frozen)

    def test_omitted_compiled_source_blocks_private_access(self):
        with tempfile.TemporaryDirectory() as directory:
            frozen = self.public_fixture(Path(directory))
            frozen['candidates'][0]['source_sha256'].pop(str(Path(directory).resolve() / 'project/plugin.json'))
            with patch.object(capture.wrapper, 'attest', return_value={}), \
                    patch.object(capture, 'reserved_inputs') as private, \
                    self.assertRaisesRegex(ValueError, 'Finalist source/build/compiler linkage differs'):
                capture.attest(frozen)
            private.assert_not_called()

    def test_plan_is_public_only_and_creates_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_json(root / 'seal.json', {'status': 'unit-test public seal'})
            with patch.object(capture, 'attest', return_value={'public': 'identity'}) as attest, \
                    patch.object(capture, 'reserved_inputs') as private, \
                    patch.object(capture.study, 'run') as host, contextlib.redirect_stdout(io.StringIO()):
                plan = capture.execute(self.arguments(root, plan=True))
            attest.assert_called_once()
            private.assert_not_called()
            host.assert_not_called()
            self.assertEqual(plan['case_count_per_comparator'], 56)
            self.assertFalse(plan['finalist_capture'])
            self.assertEqual([p.name for p in root.iterdir()], ['seal.json'])


if __name__ == '__main__':
    unittest.main()
