"""Finalize completed input metadata once; no compiler, capture or device call."""
from device34_policy import OUT,MANIFEST,offline_operation,execution_manifest
from dsp_lab.provenance import write_json

if __name__=='__main__':
    if MANIFEST.exists():raise FileExistsError(MANIFEST)
    with offline_operation(require_ready=False,preparing=True) as ctx:
        value=execution_manifest(ctx)
    write_json(MANIFEST,value)
    print(MANIFEST)
