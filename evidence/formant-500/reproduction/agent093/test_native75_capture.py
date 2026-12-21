"""Host-double capture/provenance tests; no native/plugin/reference/private access."""
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

import native75 as gate

# The adapter imports the frozen policy helpers from the current checkout.
gate.sys.path.insert(0, str(gate.ROOT/'comparison'))
import formant300_validation
from dsp_lab.provenance import bundle_hashes, sha256, write_json


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='f500-native75-double-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.project = self.root/'project'
        (self.project/'src').mkdir(parents=True)
        (self.project/'plugin.json').write_text('{"name":"test double only"}')
        (self.project/'src/own.cpp').write_text('// Never compiled or loaded.\n')
        self.binary = self.root/'double-binary.txt'
        self.binary.write_text('identity')
        self.compiler_path = self.root/'compiler.txt'; self.compiler_path.write_text('fake compiler')
        self.backend_path = self.root/'backend.txt'; self.backend_path.write_text('fake backend')
        self.settings = self.root/'settings.json'; self.settings.write_text('{}')
        self.dependency = self.root/'runtime-dependency.txt'; self.dependency.write_text('test dependency')
        self.compiler = {'compiler_command': ['test-double-never-run'],
                         'compiler_path': str(self.compiler_path), 'compiler_sha256': sha256(self.compiler_path),
                         'backend_path': str(self.backend_path), 'backend_sha256': sha256(self.backend_path),
                         'sdk_settings': self.record(self.settings)}
        self.compiler_record = self.root/'compiler.json'; write_json(self.compiler_record, self.compiler)
        self.build_path = self.root/'build.json'
        self.build = {'binary': str(self.binary), 'binary_sha256': sha256(self.binary),
                      'build_argv': [str(self.project), '--target', 'native', '--toolchain', 'gcc',
                                     '--native-toolchain', 'system', '--define', 'TEST_DOUBLE=1'],
                      'definitions': ['TEST_DOUBLE=1'],
                      **{k: self.compiler[k] for k in ('compiler',) if k in self.compiler}}
        self.build.update(compiler=self.compiler['compiler_command'],
                          compiler_path=str(self.compiler_path), compiler_sha256=sha256(self.compiler_path))
        write_json(self.build_path, self.build)
        self.candidate = {'candidate_id': 'T005', 'binary': str(self.binary),
                          'binary_sha256': sha256(self.binary), 'definitions': ['TEST_DOUBLE=1'],
                          'build_provenance': self.record(self.build_path),
                          'source_sha256': {str(self.project/'plugin.json'): sha256(self.project/'plugin.json'),
                              **{str(self.project/'src'/p): h for p, h in bundle_hashes(self.project/'src').items()}}}
        for name in ('source_archive', 'framework_archive', 'sdk_archive'):
            path = self.root/(name+'.txt'); path.write_text('test-double '+name)
            self.candidate[name] = self.record(path)
        self.seal = {'status': 'frozen_test_double_only', 'candidates': [self.candidate],
                     'compiler_attestation': self.record(self.compiler_record)}
        package = json.loads((gate.ROOT/'evidence/formant-500/agent090-dsp-lab-package.json').read_text())
        self.runtime = {'dsp_lab': gate.toolchain(), 'source_commit': 'a'*40,
                        'wheel': package['wheel'], 'functional_policy_sha256': sha256(gate.__file__),
                        'dependency_files': [self.record(self.dependency)]}
        self.seal_path, self.runtime_path = self.root/'seal.json', self.root/'runtime.json'
        self.args = SimpleNamespace(seal=self.seal_path, seal_sha=None,
                                    runtime_record=self.runtime_path, output=self.root/'run')
        self.save()
        self.inventory_patch = patch.object(formant300_validation, 'dependency_paths', return_value=[self.dependency])
        self.inventory_patch.start(); self.addCleanup(self.inventory_patch.stop)
        self.host_patch = patch.object(gate, 'HOST', Path(__file__).with_name('host_double.py').resolve())
        self.host_patch.start(); self.addCleanup(self.host_patch.stop)

    def record(self, path):
        return {'path': str(path), 'sha256': sha256(path)}

    def save(self):
        write_json(self.seal_path, self.seal); self.args.seal_sha=sha256(self.seal_path)
        write_json(self.runtime_path, self.runtime)

    def mode(self, mode):
        self.binary.write_text(mode)
        self.build['binary_sha256'] = sha256(self.binary); write_json(self.build_path, self.build)
        self.candidate['binary_sha256'] = sha256(self.binary)
        self.candidate['build_provenance'] = self.record(self.build_path)
        self.save()

    @staticmethod
    def measurements(output, f0, pitch, formant):
        # Lifecycle tests isolate orchestration. Real shared YIN and actual
        # envelope policy are exercised in test_native75_policy.py.
        return {'yin': {'frequency_hz': f0*2**(pitch/12)}, 'selected_f0_pitch_gate': True,
                'envelope_shift_gate': None if f0==500 else True,
                'envelope': None if f0==500 else {'confidence_pass': True, 'shift_st': formant}}

    def failed_run(self, exception=ValueError):
        with self.assertRaises(exception): gate.execute(self.args)
        report = json.loads((self.args.output/'report.json').read_text())
        failure = json.loads((self.args.output/'failure.json').read_text())
        self.assertEqual(report, failure)
        self.assertEqual(report['status'], 'failed_no_retry')
        self.assertFalse(report['all_requested_functional_properties_pass'])
        self.assertTrue(report['partial_audio_retained'])
        self.assertTrue((self.args.output/'failed-audio-workspace').is_dir())
        self.assertIn('traceback', report['error'])
        return report

    def test_complete_76_subprocess_capture_loop_retains_audio_and_all_75_rows(self):
        workspaces = []
        original = gate.audio_workspace
        @contextmanager
        def observed_workspace():
            with original() as path:
                workspaces.append(path)
                yield path
        with patch.object(gate, 'measure_audio', side_effect=self.measurements), patch.object(gate, 'audio_workspace', observed_workspace):
            report = gate.execute(self.args)
        self.assertEqual(report['capture_attempts'], 76)
        self.assertEqual(report['completed_captures'], 76)
        self.assertEqual(len(report['processors']['T005']['rows']), 75)
        self.assertEqual(len(list(self.args.output.glob('T005-*/output.wav'))), 76)
        self.assertFalse(report['all_requested_functional_properties_pass'])
        self.assertFalse(report['processors']['T005']['aggregate']['all_requested_native75_properties_pass'])
        self.assertTrue(report['checked_artifacts_unchanged'])
        self.assertEqual(sha256(self.args.output/'checked-artifacts.json'), report['checked_artifacts_sha256'])
        self.assertFalse(workspaces[0].exists())
        self.assertFalse((self.args.output/'failure.json').exists())
        with self.assertRaises(FileExistsError): gate.execute(self.args)

    def test_transport_failure_retains_partial_case_without_retry(self):
        for mode in ('short', 'nonfinite', 'exit'):
            with self.subTest(mode=mode):
                self.args.output = self.root/('failure-'+mode)
                self.mode(mode)
                report = self.failed_run(subprocess.CalledProcessError if mode=='exit' else ValueError)
                self.assertEqual(report['capture_attempts'], 1)
                self.assertEqual(report['completed_captures'], 0)
                case=self.args.output/'failed-audio-workspace/T005-calibration'
                self.assertTrue((case/'config.json').is_file())
                self.assertTrue((case/'manifest.json').is_file())
                self.assertTrue((case/'adapter-failure.json').is_file())
                if mode=='exit': self.assertTrue((case/'worker-failure.json').is_file())

    def test_every_manifest_contract_failure_is_retained(self):
        for key in ('plugin_sha256', 'settings', 'sample_rate', 'block_size', 'frames', 'program',
                    'reset', 'host_latency_compensation', 'normalization', 'dsp_lab', 'reported_latency_samples'):
            with self.subTest(key=key):
                self.args.output=self.root/('manifest-'+key)
                self.mode('manifest:'+key)
                report=self.failed_run()
                self.assertEqual(report['capture_attempts'],1)
                self.assertTrue((self.args.output/'failed-audio-workspace/T005-calibration/output.wav').is_file())
        self.args.output=self.root/'manifest-nan'; self.mode('nonfinite-readback')
        self.failed_run()

    def test_missing_or_nonfinite_normalized_and_physical_readbacks_fail(self):
        controls=gate.DEFAULTS
        manifest={'plugin_sha256': self.candidate['binary_sha256'], 'settings': controls,
                  'sample_rate': gate.RATE, 'block_size': gate.BLOCK, 'frames': 48000,
                  'program':0, 'reset':'fresh instance; controls before mains-on',
                  'host_latency_compensation':False, 'normalization':'none', 'dsp_lab':gate.toolchain(),
                  'reported_latency_samples':2048, 'readback':{}}
        from candidate_host import PARAMETERS
        manifest['readback']={n:{'units':controls[n], 'normalized':(controls[n]-lo)/(hi-lo)} for n,lo,hi in PARAMETERS}
        gate.validate_manifest(manifest,self.candidate,controls,48000)
        for field in ('units','normalized'):
            for value in (float('nan'), float('inf'), .12345):
                changed=copy.deepcopy(manifest); changed['readback']['Pitch'][field]=value
                with self.subTest(field=field,value=value), self.assertRaises(ValueError):
                    gate.validate_manifest(changed,self.candidate,controls,48000)
        del manifest['readback']['Pitch']
        with self.assertRaises(ValueError): gate.validate_manifest(manifest,self.candidate,controls,48000)

    def test_runtime_preflight_rejections_do_not_create_output_or_render(self):
        changes = [('dsp_lab', {}), ('source_commit', 'HEAD'), ('source_commit', 'A'*40),
                   ('functional_policy_sha256', '0'*64), ('dependency_files', []),
                   ('dependency_files', [self.record(self.dependency)]*2),
                   ('wheel', {'path':self.runtime['wheel']['path'],'sha256':'0'*64})]
        for key,value in changes:
            with self.subTest(key=key,value=value):
                old=self.runtime[key]; self.runtime[key]=value; self.save()
                with patch.object(gate,'render_float32') as renderer, self.assertRaises(ValueError): gate.execute(self.args)
                renderer.assert_not_called(); self.assertFalse(self.args.output.exists())
                self.runtime[key]=old; self.save()
        self.dependency.write_text('changed')
        with self.assertRaises(ValueError): gate.preflight(self.args)
        self.assertFalse(self.args.output.exists())

    def test_exact_public_candidate_source_build_and_compiler_linkage(self):
        original=copy.deepcopy(self.build)
        for key,value in [('binary_sha256','0'*64), ('compiler',['other']),
                          ('compiler_sha256','0'*64), ('build_argv',[str(self.project),'other']),
                          ('definitions',['OTHER=1'])]:
            with self.subTest(key=key):
                self.build=copy.deepcopy(original); self.build[key]=value
                write_json(self.build_path,self.build)
                self.candidate['build_provenance']=self.record(self.build_path); self.save()
                with self.assertRaises(ValueError): gate.preflight(self.args)
                self.assertFalse(self.args.output.exists())
        self.build=original; write_json(self.build_path,self.build)
        self.candidate['build_provenance']=self.record(self.build_path); self.save()
        self.candidate['source_sha256'].pop(str(self.project/'src/own.cpp')); self.save()
        with self.assertRaises(ValueError): gate.preflight(self.args)
        self.assertFalse(self.args.output.exists())

    def test_seal_and_candidate_identity_guards(self):
        valid=copy.deepcopy(self.seal)
        for name in ('T004','T085','T5','../T005','original'):
            self.candidate['candidate_id']=name; self.save()
            with self.subTest(name=name), self.assertRaises(ValueError): gate.preflight(self.args)
        self.seal=valid; self.candidate=self.seal['candidates'][0]
        self.seal['candidates'].append(copy.deepcopy(self.candidate)); self.save()
        with self.assertRaises(ValueError): gate.preflight(self.args)
        self.seal=valid; self.seal['candidates']=[]; self.save()
        with self.assertRaises(ValueError): gate.preflight(self.args)
        self.assertFalse(self.args.output.exists())

    def test_explicit_unpublished_local_source_requires_frozen_base_archive_patch_and_package(self):
        package_path=gate.ROOT/'evidence/formant-500/agent090-dsp-lab-package.json'
        self.runtime.update(source_kind='unpublished_patch', source_commit=None, published=False,
            base_commit='ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634',
            package_report=self.record(package_path), source_archive=self.candidate['source_archive'],
            source_patch=self.candidate['sdk_archive'])
        self.save()
        sealed,runtime,records=gate.preflight(self.args)
        self.assertIsNone(runtime['source_commit'])
        self.assertIn(self.runtime['source_archive'],records)
        for field,value in [('published',True), ('source_commit','a'*40), ('base_commit','0'*40)]:
            old=self.runtime[field]; self.runtime[field]=value; self.save()
            with self.subTest(field=field), self.assertRaises(ValueError): gate.preflight(self.args)
            self.runtime[field]=old
        self.save()
        Path(self.runtime['source_patch']['path']).write_text('changed frozen source patch')
        with self.assertRaises(ValueError): gate.preflight(self.args)
        self.assertFalse(self.args.output.exists())

    def test_independent_output_read_failure_preserves_saved_audio(self):
        original=gate.read_float32_stereo
        def altered(path, rate):
            audio=original(path,rate)
            if Path(path).name=='output.wav':
                audio=np.array(audio,copy=True); audio[0,0]+=.01
            return audio
        with patch.object(gate,'read_float32_stereo',side_effect=altered):
            report=self.failed_run()
        self.assertEqual(report['capture_attempts'],1)
        self.assertIn('Independent audio identity mismatch',report['error']['message'])

    def test_postcapture_dependency_mutation_fails_complete_matrix_without_recapture(self):
        original=gate.render_float32
        count=[0]
        def changed_after_last(command,source):
            result=original(command,source); count[0]+=1
            if count[0]==76: self.dependency.write_text('changed at end')
            return result
        with patch.object(gate,'measure_audio',side_effect=self.measurements), patch.object(gate,'render_float32',side_effect=changed_after_last):
            report=self.failed_run()
        self.assertEqual(report['capture_attempts'],76)
        self.assertEqual(len(report['processors']['T005']['rows']),75)
        self.assertIn('Frozen file hash mismatch',report['error']['message'])


if __name__=='__main__': unittest.main()
