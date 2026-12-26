"""Bind unchanged historical/reference lineage and completed actual34 witness."""
from dsp_lab.provenance import write_json
from blocked34_policy import OUT,STUDY,READY,operation,ident,functional_sources


def main():
    output=OUT/'source-functional34.json'
    if output.exists():raise FileExistsError(output)
    with operation() as ctx:
        value={'schema':'voxshift-blocked34-functional-lineage-v1','study':STUDY,
               'passed':True,'execution_binding':ident(ctx,READY),'origins':functional_sources(ctx),
               'scope':'Existing unchanged reference30/snapshot32/full-consumer33 source lineage plus completed actual34 member witness; no source test rerun, audio or timing result.'}
    write_json(output,value);print(output)


if __name__=='__main__':main()
