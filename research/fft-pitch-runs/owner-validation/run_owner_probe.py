"""Actual consumer owner lifecycle/allocation correctness; no performance timing."""
from pathlib import Path
import argparse
import json
import subprocess
from dsp_lab.cpp import get_include, include_flags
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parent
TRIAL=ROOT.parent
POLICY=Path('/private/tmp/voxshift-rolling-startup/plugins/VoxShift/src/VoxShiftRuntimePolicy.h')
PIN='000e7576c145216fbe9337f85f4b565112726754'
CXX=Path('/private/tmp/dsp-lab-magnitude25-tools/c++')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    record={'schema':'voxshift-actual-fft-owner-lifecycle-v1','status':'verifying','runs':[],
            'scope':'Native actual-consumer owner setup/lifecycle/allocation only, not CPU/sound/hardware admission.'}
    summary=out/'result.json';scratch=None
    try:
        package=toolchain();assert package['source_commit']==PIN and package['version']=='1.2.0.dev27' and not package.get('editable_install')
        binding_path=TRIAL/'source-binding27.json';binding=json.loads(binding_path.read_text())
        definitions_path=TRIAL/'composition-definitions27-full.json';definitions=json.loads(definitions_path.read_text())
        assert binding['shared_pin']==PIN and len(definitions)==27 and definitions==binding['compositions']['full']['definitions']
        assert definitions['VOXSHIFT_RESEARCH_PITCH_BACKEND']==3 and definitions['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==0
        headers={p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}
        assert len(headers)==59 and headers==binding['shared_headers']
        assert sha256(POLICY)==binding['source_files']['candidate']['VoxShiftRuntimePolicy.h']
        identities={str(p):sha256(p) for p in (POLICY,ROOT/'owner_lifecycle.cpp',Path(__file__),binding_path,definitions_path,CXX)}
        record.update(status='running',package=package,identities=identities,shared_headers=headers,definitions=definitions,
                      compiler_version=subprocess.run([str(CXX),'--version'],check=True,capture_output=True,text=True,timeout=10).stdout)
        write_json(summary,record)
        with audio_workspace() as temporary:
            scratch=Path(temporary)
            for contraction in ('compiler-default','off'):
                binary=scratch/contraction;dependency=scratch/(contraction+'.d')
                argv=[str(CXX),'-std=c++17','-O2','-fno-fast-math','-Wall','-Wextra','-Werror','-pedantic',
                      '-I'+str(POLICY.parent),*include_flags(),*['-D'+key+'='+str(value) for key,value in definitions.items()],
                      *(['-ffp-contract=off'] if contraction=='off' else []),'-MD','-MF',str(dependency),str(ROOT/'owner_lifecycle.cpp'),'-o',str(binary)]
                built=subprocess.run(argv,capture_output=True,text=True,timeout=60)
                row={'contraction':contraction,'build_argv':argv,'build_exit':built.returncode,'build_stdout':built.stdout,'build_stderr':built.stderr}
                record['runs'].append(row);write_json(summary,record)
                if built.returncode:record['status']='failed-build-retained';break
                row.update(binary_sha256=sha256(binary),dependency_manifest=dependency.read_text())
                ran=subprocess.run([str(binary)],capture_output=True,text=True,timeout=30)
                row.update(run_exit=ran.returncode,stdout=ran.stdout,stderr=ran.stderr)
                parsed=[json.loads(line) for line in ran.stdout.splitlines() if line.startswith('{')]
                row['observed']=parsed;write_json(summary,record)
                if ran.returncode or not parsed or parsed[-1]['failures']:
                    record['status']='failed-correctness-retained';break
            else:record['status']='passed-owner-lifecycle'
        assert identities=={name:sha256(name) for name in identities},'Bound source/recipe changed during probe'
        assert headers=={p.name:sha256(p) for p in (get_include()/'dsp_lab').glob('*.hpp')},'Installed closure changed'
        record['source_postcheck']=True
    except Exception as error:
        record.update(status='failed-exception-retained',error_type=type(error).__name__,error=str(error))
        raise
    finally:
        record['scratch_removed']=not scratch.exists() if scratch is not None else None
        write_json(summary,record)
    print(json.dumps({'status':record['status'],'runs':len(record['runs']),'result':str(summary)}))
    return 0 if record['status']=='passed-owner-lifecycle' else 1


if __name__=='__main__':raise SystemExit(main())
