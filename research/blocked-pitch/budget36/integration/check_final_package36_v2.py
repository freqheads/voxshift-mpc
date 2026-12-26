"""Package-only docs-successor check; no DSP/CMake/consumer/host execution."""
from pathlib import Path
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import zipfile

sys.dont_write_bytecode=True
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace,run_case

REPO=Path(__file__).resolve().parents[4]
SOURCE=Path('/private/tmp/voxshift-budget36/dsp-lab')
OUT=Path('/private/tmp/voxshift-budget36/package-final-check36-attempt2')
BASELINE_ENV=Path('/private/tmp/voxshift-budget36/published-env36')
BASELINE_PACKAGE=BASELINE_ENV/'lib/python3.13/site-packages/dsp_lab'
OLD_WHEEL=Path('/private/tmp/voxshift-budget36/package-check36/dist/freqheads_dsp_lab-1.2.0.dev36-py3-none-any.whl')
OLD='7c0f17a3e4654168d47b8e6eefb9916699415b96'
FINAL='9010bd50a0b08f38efdf98a4c5e7f1c176990312'
EVIDENCE=REPO/'evidence/blocked-pitch/budget36/shared/final-package9010-v2.json'

def ident(path):return {'path':str(path),'sha256':sha256(path),'bytes':Path(path).stat().st_size}
def byte_sha(data):return hashlib.sha256(data).hexdigest()
def write(record):write_json(OUT/'receipt.json',record)
def git(arguments):
    args=['git','-C',str(SOURCE),*arguments]
    result=subprocess.run(args,capture_output=True,check=True)
    return result.stdout,{'actual_argv':list(result.args),'returncode':result.returncode,'stdout_sha256':byte_sha(result.stdout)}
def installed_payload():
    site=BASELINE_PACKAGE.parent
    directs=list(site.glob('freqheads_dsp_lab-*.dist-info/direct_url.json'));assert len(directs)==1
    direct=json.loads(directs[0].read_text());assert direct['vcs_info']['commit_id']==OLD and not direct.get('dir_info',{}).get('editable')
    files={'dsp_lab/'+str(p.relative_to(BASELINE_PACKAGE)):sha256(p)for p in sorted(BASELINE_PACKAGE.rglob('*'))
        if p.is_file()and '__pycache__'not in p.parts and p.suffix!='.pyc'}
    return {'direct_url':direct,'direct_url_file':ident(directs[0]),'files':files}

def main():
    OUT.mkdir(exist_ok=False)
    baseline=installed_payload()
    head,head_cmd=git(['rev-parse','HEAD']);assert head.decode().strip()==FINAL
    status,status_cmd=git(['status','--porcelain']);assert not status.strip()
    names,names_cmd=git(['diff','--name-only',OLD,FINAL]);changed=names.decode().splitlines();assert changed and all(name.startswith('docs/')for name in changed)
    stat,stat_cmd=git(['diff','--stat',OLD,FINAL])
    api_diff,api_cmd=git(['diff',OLD,FINAL,'--','docs/api-index.json'])
    unchanged,unchanged_cmd=git(['diff','--exit-code',OLD,FINAL,'--','src','tests','CMakeLists.txt','cmake','MANIFEST.in','pyproject.toml','examples','tools'])
    assert not unchanged
    record={'schema':'dsp-lab-budget36-docs-successor-package-only-v1','status':'running','old_compiled_pin':OLD,'final_package_pin':FINAL,
        'scope':'Wheel/sdist build and byte/membership checks only. No CMake, DSP/consumer tests, plugin rebuild, host render, install, device, network or CPU timing. Original compilation/capture receipts remain7c.',
        'driver':ident(Path(__file__)),'python':sys.executable,'baseline_actual7c_install':baseline,
        'source_git':{'head':FINAL,'clean':True,'commands':[head_cmd,status_cmd,names_cmd,stat_cmd,api_cmd,unchanged_cmd],
            'changed_paths':changed,'all_changes_docs_only':True,'runtime_test_build_source_unchanged':True,'stat':stat.decode(),'api_version_diff':api_diff.decode()},
        'previous_verification_attempt':{'receipt':'evidence/blocked-pitch/budget36/shared/final-package9010.json','status':'retained failed supplemental assumption; build and actual7c payload equality passed before expecting a nonexistent old-wheel comment difference'},
        'stages':[]}
    write(record);work=None;archives=[]
    try:
        with audio_workspace()as work:
            record['owned_workspace']=str(work)
            source=work/'package-final-check36/sourcecopy';source.mkdir(parents=True)
            archived,archive_cmd=git(['archive','--format=tar',FINAL]);record['source_git']['archive_command']=archive_cmd
            with tarfile.open(fileobj=io.BytesIO(archived),mode='r:')as archive:archive.extractall(source,filter='data')
            record['sourcecopy_from_exact_git_commit']=True
            dist=work/'package-final-check36/dist'
            command=[sys.executable,'-m','build','--no-isolation','--outdir',str(dist),str(source)]
            env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PIP_NO_INDEX='1',PIP_NO_CACHE_DIR='1')
            env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
            built=run_case(command,env=env,capture_output=True,text=True,timeout=300)
            record['stages'].append({'stage':'build-wheel-sdist-only','actual_argv':list(built.args),'returncode':built.returncode,
                'stdout_sha256':byte_sha(built.stdout.encode()),'stdout_tail':built.stdout[-3000:],'stderr_sha256':byte_sha(built.stderr.encode()),'stderr_tail':built.stderr[-3000:]})
            write(record);built.check_returncode()
            wheels=list(dist.glob('*.whl'));sdists=list(dist.glob('*.tar.gz'));assert len(wheels)==len(sdists)==1
            wheel,sdist=wheels[0],sdists[0];archives=[wheel,sdist]
            record['built_archives']=[ident(path)for path in archives]
            with zipfile.ZipFile(wheel)as archive:
                payload={info.filename:byte_sha(archive.read(info))for info in archive.infolist()if not info.is_dir()and info.filename.startswith('dsp_lab/')}
                assert payload==baseline['files']
                record['final_wheel_package_payload_exact_actual7c_install']=True
                record['final_wheel_package_member_count']=len(payload)
                record['final_wheel_header_count']=sum(name.startswith('dsp_lab/include/dsp_lab/')and name.endswith('.hpp')for name in payload)
                assert record['final_wheel_header_count']==63
                record['final_wheel_package_sha256']=payload
                with zipfile.ZipFile(OLD_WHEEL)as earlier:
                    old_payload={info.filename:byte_sha(earlier.read(info))for info in earlier.infolist()if not info.is_dir()and info.filename.startswith('dsp_lab/')}
                differences=[{'path':name,'earlier_prepublication_wheel_sha256':old_payload.get(name),'actual7c_and_final_sha256':payload.get(name)}for name in sorted(set(old_payload)|set(payload))if old_payload.get(name)!=payload.get(name)]
                assert not differences
                record['earlier_retained_wheel_comparison']={'wheel':ident(OLD_WHEEL),'all_other_package_members_exact':True,'differences':differences,
                    'meaning':'Earlier retained wheel already contains the published comment. Its complete package payload is exactly equal to the actual7c installation and final9010 wheel.'}
            with tarfile.open(sdist,'r:gz')as archive:
                members=archive.getnames();prefix=members[0].split('/')[0]+'/'
                membership={name.removeprefix(prefix)for name in members}
                index=json.loads(archive.extractfile(prefix+'docs/api-index.json').read());assert index['version']=='1.2.0.dev36'
                old_index_raw,old_index_cmd=git(['show',OLD+':docs/api-index.json']);old_index=json.loads(old_index_raw);old_index['version']='1.2.0.dev36';assert index==old_index
                record['source_git']['commands'].append(old_index_cmd)
                record['api_index']={'version':index['version'],'only_version_changed':True,'packaged_sha256':byte_sha(archive.extractfile(prefix+'docs/api-index.json').read())}
                rows=[]
                for name in changed:
                    declared=name=='docs/api-index.json'or Path(name).suffix in('.json','.md')
                    present=name in membership
                    if declared:assert present,name
                    if present:assert archive.extractfile(prefix+name).read()==(source/name).read_bytes(),name
                    rows.append({'path':name,'manifest_declares_suffix':declared,'in_sdist':present,'source_sha256':sha256(source/name)})
                record['changed_document_membership']=rows
                record['all_new_manifest_declared_validation_records_exact']=all(row['in_sdist']for row in rows if row['manifest_declares_suffix'])
                record['unpackaged_support_files_outside_existing_manifest']=[row['path']for row in rows if not row['in_sdist']]
                record['sdist_member_count']=len(membership)
                record['new_declared_validation_records_count']=sum(row['manifest_declares_suffix']and row['path']!='docs/api-index.json'for row in rows)
            assert installed_payload()==baseline
            final_head,_=git(['rev-parse','HEAD']);final_status,_=git(['status','--porcelain']);assert final_head.decode().strip()==FINAL and not final_status.strip()
            record['source_and_actual7c_install_unchanged']=True
            record['status']='passed_package_payload_api_index_and_all_manifest_declared_validation_records'
    except BaseException as error:record.update(status='failed_retained_package_only',error=repr(error));raise
    finally:
        record.update(owned_workspace_removed=work is not None and not work.exists(),
            all_new_dist_archives_removed=bool(archives)and all(not path.exists()for path in archives),
            cleanup='New exact-Git sourcecopy, setuptools intermediates, wheel/sdist and process scratch removed by DSP Lab audio_workspace after archive/member hashes were saved. Earlier package-check36 archives and all environments left unchanged.')
        write(record)
        EVIDENCE.parent.mkdir(parents=True,exist_ok=True);assert not EVIDENCE.exists();shutil_copy=record.copy();write_json(EVIDENCE,shutil_copy)
    print(json.dumps({key:record[key]for key in('status','final_wheel_package_member_count','final_wheel_header_count','new_declared_validation_records_count','owned_workspace_removed','all_new_dist_archives_removed')}))

if __name__=='__main__':main()
