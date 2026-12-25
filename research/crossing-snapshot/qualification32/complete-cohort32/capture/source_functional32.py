"""Bind existing actual source-functional evidence without rerunning or relabeling it.

The new actual SDK32 member witness is a separate mandatory later stage. This
entrypoint validates existing30 routing and immutable32 whole-engine lineage;
it does not compile, render, claim new comparisons or replace that new witness.
"""
from dsp_lab.provenance import write_json
from snapshot32_policy import OUT,STUDY,READY,operation,ident,functional_sources


def main():
    output=OUT/'source-functional32.json'
    if output.exists():raise FileExistsError(output)
    with operation() as ctx:
        origins=functional_sources(ctx)
        value={'schema':'voxshift-snapshot32-functional-lineage-v1','study':STUDY,
               'passed':True,'execution_binding':ident(ctx,READY),'origins':origins,
               'scope':'Validation of unchanged existing actual30 routing and reviewed32 whole-engine/lifecycle records only; no old receipt relabel, new comparison, compile or render. Fresh actual SDK32 witness remains mandatory.'}
    write_json(output,value);print(output)


if __name__=='__main__':main()
