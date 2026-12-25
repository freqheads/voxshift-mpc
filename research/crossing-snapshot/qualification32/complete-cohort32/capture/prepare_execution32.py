"""Freeze actual32 capture inputs only after tooling and every build parent exist.

No compiler, host, device or test execution. Missing/pending publication, builds
or actual parent observations fail before any execution manifest is written.
"""
import time
from dsp_lab.provenance import write_json
from snapshot32_policy import (OUT,Q30,SDK32,STUDY,SOURCE,TOOLS,MANIFEST,
    operation,ident,role_origins)


def main():
    if MANIFEST.exists():raise FileExistsError(MANIFEST)
    with operation(require_ready=False,preparing=True) as ctx:
        value={'schema':'voxshift-snapshot32-execution-manifest-v1','study':STUDY,
            'source_binding':ident(ctx,SOURCE),'capture_tools':ident(ctx,TOOLS),
            'tested30_python_contract':ident(ctx,OUT/'tested30-python-contract.json'),
            'build_observations':ident(ctx,OUT/'build-observations32.json'),
            'compiled_runtime':ctx['runtime30'],'capture_tools_package':ctx['tools']['package'],
            'runtime30_origins':ctx['source32']['runtime30_origins'],
            'runtime30_installation':ctx['runtime30_installation'],
            'sdk32_preparation':ident(ctx,SDK32/'preparation32.json'),
            'sdk32_build':ident(ctx,SDK32/'build32.json'),'role_origins':role_origins(ctx),
            'witness_builds':{c:v['receipt'] for c,v in ctx['witnesses'].items()},
            'compiled_dependencies':ctx['new_dependencies'],'sdk_depfiles':ctx['new_depfiles'],
            'created_unix':time.time(),
            'scope':'Actual immutable source/runtime/tooling/build readiness inputs only; no execution, witness, output, callback or admission result.'}
    write_json(MANIFEST,value);print(MANIFEST)


if __name__=='__main__':main()
