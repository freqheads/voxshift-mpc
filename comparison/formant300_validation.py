#!/usr/bin/env python3
"""F300 source/build attestation around the shared VoxShift frozen validator.

The unchanged formant200_validation module owns all 56-case hosting/metrics and
engineering policy. This adapter only enforces this round's mandatory complete
source artifacts and historical development byte check. No audio is read here.
"""
import argparse
import importlib.util
import sys
import sysconfig
from pathlib import Path
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json
import formant_study as study
import formant200_validation as validation



def dependency_paths():
    """F300's explicit executed-code/SDK dependency inventory; no audio access."""
    root=Path(study.__file__).resolve().parents[1]
    paths={Path(sys.executable).resolve(),root/'requirements-dsp-lab.txt'}
    for folder in (root/'comparison',root/'scripts',root/'framework'):
        paths.update(p.resolve() for p in folder.rglob('*') if p.is_file()
                     and '__pycache__' not in p.parts and p.suffix!='.pyc')
    for name in ('dsp_lab','numpy','scipy','pedalboard'):
        spec=importlib.util.find_spec(name)
        if spec is None or spec.origin is None:raise ValueError('Missing study dependency: '+name)
    # Include sibling native modules (pedalboard_native), package-owned shared
    # libraries, and the interpreter's stdlib/extensions as well as packages.
    folders={Path(sysconfig.get_path(name)).resolve()
             for name in ('stdlib','platstdlib','purelib','platlib')}
    for folder in folders:
        paths.update(p.resolve() for p in folder.rglob('*') if p.is_file()
            and not {'__pycache__','tests','benchmarks'}.intersection(p.parts)
            and p.suffix in ('.py','.so','.dylib'))
    framework=sysconfig.get_config_var('PYTHONFRAMEWORK')
    if framework:
        paths.add((Path(sysconfig.get_config_var('PYTHONFRAMEWORKPREFIX')) /
            (framework+'.framework')/'Versions'/sysconfig.get_python_version()/framework).resolve(strict=True))
    return sorted(paths)


def attest(frozen):
    """Verify source-built comparator identities and all sealed build artifacts.

    Missing files raise filesystem errors; changed identities, incomplete source
    records, or a failed 196-case development check raise ValueError. Hashing uses
    DSP Lab; build/source meanings and the two comparator names are VoxShift policy.
    """
    adapter=validation.checked_file(frozen['attestation_adapter'])
    if adapter!=Path(__file__).resolve():
        raise ValueError('F300 attestation adapter differs from sealed entry point')
    byte_check=validation.checked_file(frozen['comparator_development_byte_check'])
    agreement=study.read_json(byte_check)
    expected={(name,suite,f'user-{i:02}/'+study.case_name(f))
              for name in ('original','B088') for suite,count in (('f100',6),('f200',8))
              for i in range(count) for f in validation.FORMANTS}
    rows=agreement['rows']
    actual=[(r['comparator'],r['suite'],r['id']) for r in rows]
    if (agreement['cases']!=196 or len(actual)!=196 or set(actual)!=expected
            or agreement['all_samples_byte_equal'] is not True
            or any(r['samples_byte_equal'] is not True for r in rows)):
        raise ValueError('Mandatory development comparator agreement is incomplete')
    compiler_path=validation.checked_file(frozen['compiler_attestation'])
    compiler=study.read_json(compiler_path)
    dependencies=frozen['dependency_files']
    declared=[str(Path(record['path']).resolve()) for record in dependencies]
    if len(set(declared))!=len(declared) or set(declared)!={str(p) for p in dependency_paths()}:
        raise ValueError('Executed-code/SDK dependency inventory differs')
    records=[*dependencies,frozen['attestation_adapter'],frozen['comparator_development_byte_check'],
        frozen['compiler_attestation'],{'path':compiler['compiler_path'],'sha256':compiler['compiler_sha256']},
        {'path':compiler['backend_path'],'sha256':compiler['backend_sha256']},compiler['sdk_settings']]
    if set(frozen['comparators'])!={'original','B088'}:
        raise ValueError('Both source-built comparators are required')
    for name,entry in frozen['comparators'].items():
        binary=validation.checked_file({'path':entry['binary'],'sha256':entry['binary_sha256']})
        build_path=validation.checked_file(entry['build_provenance'])
        build=study.read_json(build_path)
        if entry['project_manifest']!={'path':str(Path(build['source_project'])/'plugin.json'),'sha256':build['plugin_manifest_sha256']}:
            raise ValueError('Comparator project manifest linkage differs: '+name)
        if build['compiler']!=compiler['compiler_command']:
            raise ValueError('Comparator compiler differs: '+name)
        if (build['name']!=name or build['binary']!=str(binary)
                or build['binary_sha256']!=entry['binary_sha256']
                or build['source_sha256']!=entry['source_sha256']
                or build['definitions']!=entry['definitions']
                or build['source_archive']!=entry['source_archive']
                or build['framework_archive']!=entry['framework_archive']
                or build['sdk_archive']!=entry['sdk_archive']):
            raise ValueError('Comparator source/build declaration differs: '+name)
        records.extend([{'path':entry['binary'],'sha256':entry['binary_sha256']},
            entry['build_provenance'],entry['source_archive'],entry['framework_archive'],
            entry['sdk_archive'],entry['project_manifest']])
        records.extend({'path':path,'sha256':digest} for path,digest in entry['source_sha256'].items())
    for candidate in frozen['candidates']:
        records.append(candidate['source_archive'])
    unique={}
    for record in records:
        path=str(validation.checked_file(record))
        if path in unique and unique[path]!=record['sha256']:
            raise ValueError('Conflicting frozen artifact identities')
        unique[path]=record['sha256']
    return unique


def execute(args):
    """Run once; publish completed report only after post-render attestation.

    Final output/report and internal core report must be new. The shared validator
    preserves partial audio and a core report; the final report appears only when
    all frozen cases and both source attestations succeed. Caller owns cleanup.
    """
    if args.report.exists() or args.output_root.exists():
        raise FileExistsError('F300 output root/report already exists')
    manifest=study.read_json(args.manifest)
    seal=validation.checked_file(manifest['frozen_root']);frozen=study.read_json(seal)
    before=attest(frozen)
    core_path=args.report.with_name(args.report.stem+'-core.json')
    if core_path.exists():raise FileExistsError('Internal core report already exists')
    core_args=SimpleNamespace(manifest=args.manifest,output_root=args.output_root,report=core_path)
    try:
        report=validation.execute(core_args)
        after=attest(frozen)
        if before!=after:raise ValueError('Frozen source/build artifacts changed')
        report['f300_source_attestation']={'before':before,'after':after,
            'adapter_sha256':sha256(__file__),'core_report_sha256':sha256(core_path),
            'meaning':'New known-source builds, complete artifacts, and scoped development sample agreement; no retroactive old-binary source proof.'}
        write_json(args.report,report)
        return report
    except Exception as error:
        if getattr(core_args,'_owned_root',False):
            write_json(args.output_root/'failure.json',{'status':'failed','completed':False,'error':str(error)})
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output-root',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    execute(parser.parse_args())


if __name__=='__main__':main()
