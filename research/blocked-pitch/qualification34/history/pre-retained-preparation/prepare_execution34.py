"""Freeze completed root-bound34 prerequisites; no compile/render/device work."""
from dsp_lab.provenance import write_json
from blocked34_policy import (MANIFEST,SOURCE,INPUTS,TOOLS,SDK34,STUDY,
    operation,ident,role_origins,witness_receipt)


def main():
    if MANIFEST.exists():raise FileExistsError(MANIFEST)
    with operation(require_ready=False,preparing=True) as ctx:
        value={'schema':'voxshift-blocked34-execution-manifest-v1','study':STUDY,
               'source_binding':ident(ctx,SOURCE),'root_inputs':ident(ctx,INPUTS),
               'compiled_runtimes':ctx['compiled_runtimes'],'capture_tools':ident(ctx,TOOLS),
               'sdk_build34':ident(ctx,SDK34/'build34.json'),'role_origins':role_origins(ctx),
               'native_witness':witness_receipt(ctx,'native')}
    write_json(MANIFEST,value);print(MANIFEST)


if __name__=='__main__':main()
