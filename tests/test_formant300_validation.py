"""F300 mandatory source-attestation gates using temporary synthetic metadata."""
from pathlib import Path
from types import SimpleNamespace
import sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'comparison'))
import formant300_validation as runner
from dsp_lab.provenance import write_json,sha256

class SourceAttestationTests(unittest.TestCase):
    def test_runtime_inventory_covers_loaded_native_and_standard_modules(self):
        import ctypes, hashlib, importlib, json
        import numpy.fft, scipy.signal, scipy.io.wavfile, pedalboard
        inventory=set(runner.dependency_paths())
        for module in tuple(sys.modules.values()):
            origin=getattr(module,'__file__',None)
            if origin and Path(origin).suffix in ('.py','.so','.dylib'):
                path=Path(origin).resolve()
                # Test runners and this test module are not executed by the
                # frozen validator. Check interpreter/package runtime paths.
                if 'site-packages' in path.parts or 'lib-dynload' in path.parts:
                    self.assertIn(path,inventory)
        self.assertIn(Path(sys.executable).resolve(),inventory)
        native=importlib.util.find_spec('pedalboard_native')
        self.assertIsNotNone(native)
        self.assertIn(Path(native.origin).resolve(),inventory)

    def fixture(self,directory):
        root=Path(directory).resolve()
        def artifact(name,content='unit fixture'):
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content)
            return {'path':str(path),'sha256':sha256(path)}
        compiler=artifact('compiler.bin');settings=artifact('SDKSettings.json','{}')
        c={'compiler_command':['unit-cxx'],'compiler_path':compiler['path'],'compiler_sha256':compiler['sha256'],
            'backend_path':compiler['path'],'backend_sha256':compiler['sha256'],'sdk_settings':settings}
        compiler_record=root/'compiler.json';write_json(compiler_record,c)
        rows=[{'comparator':name,'suite':suite,'id':f'user-{i:02}/'+runner.study.case_name(f),'samples_byte_equal':True}
              for name in ('original','B088') for suite,count in (('f100',6),('f200',8))
              for i in range(count) for f in runner.validation.FORMANTS]
        check=root/'agreement.json';write_json(check,{'cases':196,'all_samples_byte_equal':True,'rows':rows})
        frozen={'dependency_files':[compiler], 'attestation_adapter':{'path':runner.__file__,'sha256':sha256(runner.__file__)},
            'compiler_attestation':{'path':str(compiler_record),'sha256':sha256(compiler_record)},
            'comparator_development_byte_check':{'path':str(check),'sha256':sha256(check)},
            'comparators':{},'candidates':[{'source_archive':artifact('candidate.tar.gz')}]}
        for name in ('original','B088'):
            binary=artifact(name+'/plugin.bin');source=artifact(name+'/project/src/VoiceEngine.h');project=artifact(name+'/project/plugin.json','{}')
            entry={'binary':binary['path'],'binary_sha256':binary['sha256'],'source_sha256':{source['path']:source['sha256']},
                'definitions':['VOXSHIFT_EXPERIMENTAL_FORMANT=0'],'source_archive':artifact(name+'/project-source.tar.gz'),
                'framework_archive':artifact(name+'/framework.tar.gz'),'sdk_archive':artifact(name+'/sdk.tar.gz'),'project_manifest':project}
            build={k:entry[k] for k in ('binary','binary_sha256','source_sha256','definitions','source_archive','framework_archive','sdk_archive')}
            build.update(name=name,source_project=str(root/name/'project'),plugin_manifest_sha256=project['sha256'],compiler=c['compiler_command'])
            bp=root/name/'build.json';write_json(bp,build);entry['build_provenance']={'path':str(bp),'sha256':sha256(bp)}
            frozen['comparators'][name]=entry
        self._dependency_patch=__import__('unittest.mock',fromlist=['patch']).patch.object(runner,'dependency_paths',return_value=[Path(compiler['path'])])
        self._dependency_patch.start();self.addCleanup(self._dependency_patch.stop)
        return frozen

    def test_required_sources_and_mutation_are_verified(self):
        with tempfile.TemporaryDirectory() as directory:
            frozen=self.fixture(directory);self.assertTrue(runner.attest(frozen))
            path=Path(frozen['comparators']['B088']['source_archive']['path']);path.write_text('changed')
            with self.assertRaises(ValueError):runner.attest(frozen)

    def test_missing_candidate_archive_blocks_attestation(self):
        with tempfile.TemporaryDirectory() as directory:
            frozen=self.fixture(directory);Path(frozen['candidates'][0]['source_archive']['path']).unlink()
            with self.assertRaises(FileNotFoundError):runner.attest(frozen)

    def test_missing_duplicate_and_changed_dependencies_block_attestation(self):
        with tempfile.TemporaryDirectory() as directory:
            frozen=self.fixture(directory);record=frozen['dependency_files'][0]
            frozen['dependency_files']=[]
            with self.assertRaises(ValueError):runner.attest(frozen)
            frozen['dependency_files']=[record,record]
            with self.assertRaises(ValueError):runner.attest(frozen)
            frozen['dependency_files']=[record]
            Path(record['path']).write_text('changed runtime dependency')
            with self.assertRaises(ValueError):runner.attest(frozen)

    def test_incomplete_development_check_cannot_be_attested(self):
        with tempfile.TemporaryDirectory() as directory:
            frozen=self.fixture(directory);record=frozen['comparator_development_byte_check'];p=Path(record['path'])
            data=runner.study.read_json(p);data['rows'].pop();write_json(p,data);record['sha256']=sha256(p)
            with self.assertRaises(ValueError):runner.attest(frozen)

    def test_existing_output_is_preserved_before_manifest_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);marker=root/'keep.txt';marker.write_text('keep')
            args=SimpleNamespace(manifest=root/'absent.json',output_root=root,report=root/'report.json')
            with self.assertRaises(FileExistsError):runner.execute(args)
            self.assertEqual([p.name for p in root.iterdir()],['keep.txt'])
