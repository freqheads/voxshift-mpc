"""Run the existing tracker fixture adaptation with DSP Lab exact comparison."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time

sys.dont_write_bytecode = True
SHARED = Path('/private/tmp/voxshift-budget36/dsp-lab/src')
sys.path.insert(0, str(SHARED))
import dsp_lab
from dsp_lab.cpp import compare_programs, get_include

ROOT = Path('/private/tmp/voxshift-budget36/consumer-exact36')
FROZEN = Path('/private/tmp/voxshift-blocked34-sdk-successor/projects34/candidate34/src')

def inventory(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}

def write(record):
    (ROOT/'tracker-comparison.json').write_text(json.dumps(record,indent=2)+'\n')

def main():
    assert dsp_lab.__version__ == '1.2.0.dev36'
    shared = inventory(get_include())
    frozen = inventory(FROZEN)
    candidate = inventory(ROOT/'src')
    prior = json.loads(Path('/private/tmp/voxshift-blocked34-sdk-successor/build34.json').read_text())
    definitions = prior['candidate34']['definitions']
    assert len(definitions) == 28
    sdk = Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
    flags = ['-isystem',str(sdk/'usr/include/c++/v1'),'-std=c++17','-O2','-Wall','-Wextra']
    flags += ['-D'+k+'='+str(v) for k,v in definitions.items()]
    record = {'schema':'voxshift-consumer-exact36-tracker-comparison-v1','status':'running',
              'objective':'Every named actual AdaptiveVoiceResult field each tick and published CMNDF curve exactly preserved by the consumer-only confidence guard and sliding loads.',
              'scope':'Synthetic tracker correctness only; no audio rendering, private material, callback CPU measurements, SDK execution, device, defaults or production source changes.',
              'python':sys.executable,'dsp_lab_module':dsp_lab.__file__,'shared_headers_before':shared,
              'source_provenance':json.loads((ROOT/'source-provenance.json').read_text()),
              'definitions':definitions,'started_unix':time.time(),'comparisons':{}}
    write(record)
    try:
        for name, extra in [('production-default',[]),('contraction-off',['-ffp-contract=off'])]:
            print('START '+name,flush=True)
            result = compare_programs(ROOT/'adaptive_voice_tracker_probe.exact36.cpp',
                [FROZEN,get_include()],[ROOT/'src',get_include()],compiler='clang++',
                flags=flags+extra,timeout=300.)
            record['comparisons'][name]=result
            write(record)
            assert result['equal'], (name,result['first_differing_byte'])
            print('PASS '+name+' bytes='+str(result['variants'][0]['bytes']),flush=True)
        record['shared_headers_unchanged']=shared==inventory(get_include())
        record['frozen_source14_unchanged']=frozen==inventory(FROZEN)
        record['candidate_source14_unchanged']=candidate==inventory(ROOT/'src')
        assert all(record[k] for k in ('shared_headers_unchanged','frozen_source14_unchanged','candidate_source14_unchanged'))
        record['status']='passed_exact_tracker_streams'
    except BaseException as error:
        record.update(status='failed_retained',error=repr(error))
        if isinstance(error,subprocess.CalledProcessError):
            record.update(failed_argv=error.cmd,failed_stderr=error.stderr.decode(errors='replace') if isinstance(error.stderr,bytes) else error.stderr)
        raise
    finally:
        record.update(ended_unix=time.time(),cleanup='DSP Lab compare_programs context removed each owned reference/candidate binary and raw semantic stream on success or failure.')
        write(record)

if __name__=='__main__':main()
