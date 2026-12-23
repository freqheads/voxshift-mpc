"""Run VoxShift's actual-library CPU cases in an owned MPC temporary folder.

Uses the existing SDK Remote transport and DSP Lab's paired timing/statistics.
No plugin installation, service change, governor change or app restart occurs.
Device allocation/affinity and VoxShift workload are explicit adapter policy.
"""
import argparse
import io
import json
from pathlib import Path
import shlex
import sys
import tarfile

from dsp_lab.benchmark import paired_order, summarize_pairs
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json
from cpu20 import (CASES, ROOT, fixed_state_comparison, quality_comparison,
                   verified_build, verified_runner)

sys.path.insert(0,str(ROOT/'scripts'))
from mpc_remote import Remote


def smoke_comparison(reference, candidate):
    """Check actual remote dump hashes/sizes plus untimed fixed-state evidence."""
    return quality_comparison(*(
        {'sha256': row.get('output_sha256'), 'bytes': row.get('output_bytes'),
         'readback': row} for row in (reference, candidate)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host',required=True)
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--pairs',type=int,default=6)
    parser.add_argument('--rate',type=int,default=48000)
    parser.add_argument('--block',type=int,default=128)
    parser.add_argument('--warmup',type=int,default=256)
    parser.add_argument('--iterations',type=int,default=1500)
    parser.add_argument('--core',type=int,default=7)
    parser.add_argument('--input',default='pad')
    parser.add_argument('--cases',default=','.join(CASES))
    args=parser.parse_args()
    cases=args.cases.split(',')
    if any(case not in CASES for case in cases):raise ValueError('Unknown VoxShift case')
    input_path=None
    input_identity={'kind':'sdk-built-in','name':args.input,'policy':'Two seconds rounded down to whole callbacks, repeated without reset'}
    if args.input not in ('pad','tone','noise','silence','drums','pluck'):
        input_path=Path(args.input).resolve()
        samples=read_float32_stereo(input_path,args.rate)
        if len(samples)<2*args.rate:
            raise ValueError('Input must be finite stereo float32 WAV at the requested rate, at least two seconds')
        input_identity={'kind':'float32-wav','sha256':sha256(input_path),'frames':len(samples),'sample_rate':args.rate,
            'policy':'First two seconds rounded down to whole callbacks, no resampling/normalization; repeated without reset'}
    order=paired_order(args.pairs)
    builds={key:verified_build(path) for key,path in [('reference',args.reference),('candidate',args.candidate)]}
    runner=verified_runner()
    files={'probe':Path(runner['binaries']['arm64']),
           'reference.so':Path(builds['reference']['libraries']['arm64']),
           'candidate.so':Path(builds['candidate']['libraries']['arm64'])}
    if input_path:files['input.wav']=input_path
    expected={key:sha256(path) for key,path in files.items()}
    payload=io.BytesIO()
    with tarfile.open(fileobj=payload,mode='w') as archive:
        for name,path in files.items():archive.add(path,arcname=name)
    args.out.mkdir(parents=True,exist_ok=False)
    record={'schema':'voxshift-cpu20-mpc-v1','status':'preparing','builds':builds,'runner':runner,
        'file_sha256':expected,'core_affinity':args.core,'priority':'ordinary; no nice executable assumed',
        'sample_rate':args.rate,'block_size':args.block,'input':input_identity,'pair_count':args.pairs,
        'warmup_iterations':args.warmup,'iterations':args.iterations,
        'smoke_warmup_iterations':(4096+args.block-1)//args.block,
        'smoke_iterations':(16384+args.block-1)//args.block,
        'scope':'Actual VST2 callback batches on MPC ARM64, SDK host adapter, temporary files only. No worst-case deadline or listening claim.',
        'cases':{},'smoke':{}}
    def save():write_json(args.out/'summary.json',record)
    remote=Remote(args.host)
    directory=None
    def run(command,timeout=120):
        code,output,error=remote.text(command,timeout=timeout)
        if code:raise RuntimeError(str({'returncode':code,'stdout':output,'stderr':error}))
        return output
    try:
        directory=run('mktemp -d /tmp/voxshift-cpu20.XXXXXX').strip()
        if not directory.startswith('/tmp/voxshift-cpu20.') or any(c.isspace() for c in directory):
            raise RuntimeError('Unexpected temporary directory')
        record['remote_directory']=directory;save()
        code,output,error=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=payload.getvalue(),timeout=30)
        if code:raise RuntimeError(error)
        run('chmod 755 '+shlex.quote(directory+'/probe'))
        identity=run('uname -m\nuname -r\ncat /proc/loadavg\ncat /sys/devices/system/cpu/cpu'+str(args.core)+'/cpufreq/scaling_governor 2>/dev/null || true')
        if identity.splitlines()[0]!='aarch64':raise RuntimeError('This cohort requires the ARM64 MPC')
        record['device_identity']=identity
        inventory=run('sha256sum '+shlex.join([directory+'/'+name for name in files]))
        actual={line.split()[-1].rsplit('/',1)[-1]:line.split()[0] for line in inventory.splitlines()}
        if actual!=expected:raise RuntimeError('Transferred binary hashes differ')
        input_argument=directory+'/input.wav' if input_path else args.input
        prefix=['taskset','-c',str(args.core)]
        def run_probe(command,tag):
            # Keep malformed JSON and nonzero subprocess diagnostics too.
            code,output,error=remote.text(shlex.join(command),timeout=120)
            write_json(args.out/(tag+'-execution.json'),{'command':command,'returncode':code,'stdout':output,'stderr':error})
            if code:raise RuntimeError('Probe failed: '+tag)
            return json.loads(output)
        for case in cases:
            smoke={}
            for label in ('reference','candidate'):
                destination=directory+'/'+case+'-'+label+'.f32'
                command=prefix+[directory+'/probe',directory+'/'+label+'.so',case,str(args.rate),str(args.block),str(record['smoke_warmup_iterations']),str(record['smoke_iterations']),input_argument,destination]
                sample=run_probe(command,case+'-smoke-'+label)
                sample['output_sha256']=run('sha256sum '+shlex.quote(destination)).split()[0]
                sample['output_bytes']=int(run('wc -c < '+shlex.quote(destination)).strip())
                smoke[label]=sample
            smoke['comparison']=smoke_comparison(smoke['reference'],smoke['candidate'])
            record['smoke'][case]=smoke;save()
            if not smoke['comparison']['equal']:
                raise RuntimeError('Actual ARM functional smoke differs: '+case)
            pairs=[]
            for index,labels in enumerate(order):
                row={'order':list(labels)}
                for label in labels:
                    command=prefix+[directory+'/probe',directory+'/'+label+'.so',case,str(args.rate),str(args.block),str(args.warmup),str(args.iterations),input_argument]
                    row[label]=run_probe(command,case+'-pair'+str(index)+'-'+label)
                    write_json(args.out/(case+'-pair'+str(index)+'-'+label+'.json'),row[label])
                row['comparison']=fixed_state_comparison(row['reference'],row['candidate'])
                if not row['comparison']['equal']:raise RuntimeError('Measured controls, terminal audio or fixed-latency contract differs: '+case)
                pairs.append(row)
                record['cases'][case]=summarize_pairs(pairs);save()
            print(case,'CPU reduction percent',record['cases'][case]['statistics']['cpu']['reduction_percent']['median'],flush=True)
        record['status']='passed_declared_smoke_and_timing';save()
    except Exception as error:
        record.update(status='failed',error=str(error),failure_outputs_retained_in=directory);save();raise
    finally:
        remote.close()


if __name__=='__main__':main()
