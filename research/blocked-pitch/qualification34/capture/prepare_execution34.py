"""Freeze completed root-bound34 prerequisites; no compile/render/device work."""
from dsp_lab.provenance import write_json
from blocked34_policy import (MANIFEST,SOURCE,INPUTS,TOOLS,SDK34,STUDY,SDK32_PROOF,
    operation,ident,file_identity,role_origins,witness_receipt)


def main():
    if MANIFEST.exists() or SDK32_PROOF.exists():raise FileExistsError('Fresh metadata proof/manifest only')
    with operation(require_ready=False,preparing=True) as ctx:
        proof=ctx['retired_sdk32_proof34']
        value={'schema':'voxshift-blocked34-execution-manifest-v1','study':STUDY,
               'source_binding':ident(ctx,SOURCE),'root_inputs':ident(ctx,INPUTS),
               'compiled_runtimes':ctx['compiled_runtimes'],'capture_tools':ident(ctx,TOOLS),
               'sdk_build34':ident(ctx,SDK34/'build34.json'),'role_origins':role_origins(ctx),
               'native_witness':witness_receipt(ctx,'native')}
    # Write once only after the read-only ArtifactSnapshot closes. Subsequent
    # operations compare this proof against fresh physical dependency hashes.
    write_json(SDK32_PROOF,proof)
    value['historical_sdk32_dependency_proof']=file_identity(SDK32_PROOF)
    write_json(MANIFEST,value);print(MANIFEST)


if __name__=='__main__':main()
