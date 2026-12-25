"""Root-only prospective final binding after shared28 publication/fresh install.

Updates only these two owned recipe trees; never requirements/maintained DSP.
No build/render/timing/device execution. Saves every changed prospective source.
"""
from pathlib import Path
import argparse,copy,json,re,shutil
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,toolchain,write_json
OUT=Path(__file__).resolve().parent
PENDING='PENDING_IMMUTABLE_PIN28'
def ident(path):return {'path':str(path),'sha256':sha256(path)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pin',required=True);args=p.parse_args();pin=args.pin
    if not re.fullmatch('[0-9a-f]{40}',pin):raise ValueError('Full immutable published40-hex pin required')
    package=toolchain()
    if package.get('source_commit')!=pin or package.get('version')!='1.2.0.dev28' or package.get('editable_install'):raise ValueError('Fresh noneditable dev28 installation must match root published pin')
    actual={p.name:sha256(p) for p in sorted((get_include()/'dsp_lab').glob('*.hpp'))}
    if len(actual)!=61:raise ValueError('Expected complete61-header installation')
    # Validate both before mutating either tree.
    staged=[]
    for dirname in ('finite-only','plan-bank-only'):
        out=OUT/'studies'/dirname;bpath=out/'source-binding28.json';binding=json.loads(bpath.read_text())
        if (out/'execution-binding28.json').exists() or (out/'published-binding28.json').exists() or (out/'build28-full.json').exists():raise ValueError('Fresh unbound/unbuilt tree required')
        prepared=json.loads((out/'preparation-manifest28.json').read_text())
        if prepared.get('status')!='source_only_pending_no_builds_or_measurements':raise ValueError('Prospective preparation manifest required')
        for relative,digest in prepared['files'].items():
            if sha256(out/relative)!=digest:raise ValueError('Prepared source/policy/definitions/inputs/gates changed: '+relative)
        if binding['shared_pin']!=PENDING or binding['shared_headers']!=actual:raise ValueError('Installed headers differ from frozen prepared shared source')
        for role,root in binding['source_roots'].items():
            if {p.name:sha256(p) for p in sorted(Path(root).iterdir()) if p.is_file()}!=binding['source_files'][role]:raise ValueError('Frozen source14 changed')
        for item in binding['bound_inputs'].values():
            if sha256(item['path'])!=item['sha256']:raise ValueError('Frozen prerequisite changed before final binding: '+item['path'])
        changes={}
        for path in out.glob('*.py'):
            text=path.read_text()
            if PENDING in text:changes[path]=text.replace(PENDING,pin).encode()
        policy_path=out/'render-fft-trial-policy28.json';policy=json.loads(policy_path.read_text())
        if policy['shared_api']['immutable_pin']!=PENDING:raise ValueError('Expected pending prospective policy')
        policy['shared_api']['immutable_pin']=pin;changes[policy_path]=(json.dumps(policy,indent=2)+'\n').encode()
        telemetry_path=out/'telemetry-probe-source28.json';telemetry=json.loads(telemetry_path.read_text());telemetry['target_shared_pin']=pin;changes[telemetry_path]=(json.dumps(telemetry,indent=2)+'\n').encode()
        binding['shared_pin']=pin;binding['dsp_lab']=package;binding['status']='immutable_published_fresh_noneditable_headers_verified_source_only_no_build'
        binding['shared_headers_scope']={'kind':'Fresh noneditable published Git-pin installation exact versus frozen prepared source map','path':str(get_include()/'dsp_lab'),'expected_count':61}
        import hashlib
        binding['candidate_render_plan']['policy_source']['sha256']=hashlib.sha256(changes[policy_path]).hexdigest()
        changes[bpath]=(json.dumps(binding,indent=2)+'\n').encode()
        staged.append((out,changes))
    for out,changes in staged:
        archive=out/'prospective-snapshots';archive.mkdir(exist_ok=False)
        receipt={'schema':'voxshift-render-fft28-published-binding-v1','package':package,'prepared_manifest':ident(out/'preparation-manifest28.json'),'scope':'Root source binding only; no build/render/timing/install/network/device action','pre_binding_files':json.loads((out/'preparation-manifest28.json').read_text())['files'],'changes':{}}
        for path,data in changes.items():
            shutil.copyfile(path,archive/path.name);before=sha256(path);path.write_bytes(data)
            receipt['changes'][path.name]={'before_sha256':before,'after_sha256':sha256(path),'prospective_copy':ident(archive/path.name)}
        receipt['post_binding_files']={name:sha256(out/name) for name in receipt['pre_binding_files']}
        receipt['changed_files']=[name for name in receipt['pre_binding_files'] if receipt['pre_binding_files'][name]!=receipt['post_binding_files'][name]]
        write_json(out/'published-binding28.json',receipt)
        print(out/'published-binding28.json')
if __name__=='__main__':main()
