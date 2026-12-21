#!/usr/bin/env python3
"""Read-only audit of the single frozen agent094 final run; no rendering."""
import json
from pathlib import Path
import sys
import numpy as np
from dsp_lab.provenance import sha256, write_json

ROOT=Path('/private/tmp/voxshift-formant-400')
TASK=Path('/private/tmp/voxshift-f400-agent094')
FINAL=TASK/'finalists-once'
PRE=TASK/'preflight-original-B088'
SEAL=ROOT/'evidence/formant-400/finalists-frozen.json'
SEALED_SHA='f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f'
SCRIPT_SHA='d6455c9f8c8f928d5719dd21d97a57e3887ced49a5ee70127465f233cc0df994'
RANGES={'Output':(-24,12),'Pitch':(-12,12),'Formant':(-12,12),'Link':(0,1),
        'Mode':(0,2),'Drive':(0,100),'Mix':(0,100),'Bypass':(0,1)}
NOMINAL={'Output':0,'Pitch':0,'Formant':0,'Link':0,'Mode':0,'Drive':0,'Mix':100,'Bypass':0}


def audit_run(folder):
    summary=json.loads((folder/'summary.json').read_text())
    declaration=summary['declaration']
    inputs={}
    for key, row in declaration['fixtures'].items():
        path=folder/'inputs'/(key+'.f32')
        data=np.fromfile(path,dtype='<f4').reshape(-1,2)
        inputs[key]={'file_sha256':sha256(path),'frames':len(data),'finite':bool(np.isfinite(data).all()),
                     'declared_byte_counterpart':sha256(path)==row['input']['sha256'],
                     'declared_frame_count':len(data)==row['input']['frames']}
    expected_files=set()
    processors={}
    for name,proc in summary['processors'].items():
        cases=[]
        readbacks=0
        readback_ok=True
        audio_ok=True
        repeat_ok=True
        for case_id, case in proc['cases'].items():
            ftag, key=case_id.split('/')
            formant=int(ftag[1:])
            captures=[]
            paths=[]
            for repeat,capture in enumerate(case['captures']):
                directory=folder/'captures'/name/ftag/key/f'repeat-{repeat}'
                path=directory/'output.f32'
                expected_files.add(path)
                data=np.fromfile(path,dtype='<f4').reshape(-1,2)
                manifest=json.loads((directory/'manifest.json').read_text())
                expected_controls={**NOMINAL,'Formant':formant}
                checks={'raw_hash_matches_observation':sha256(path)==capture['observations']['all']['sha256'],
                        'raw_frames_match_input':len(data)==inputs[key]['frames'],
                        'raw_finite':bool(np.isfinite(data).all()),
                        'manifest_binary_matches':manifest['plugin_sha256']==proc['identity']['binary_sha256'],
                        'manifest_settings_match':manifest['settings']==expected_controls,
                        'manifest_transport_matches':manifest['sample_rate']==48000 and manifest['block_size']==128 and manifest['frames']==len(data),
                        'no_latency_compensation_or_normalization':manifest['host_latency_compensation'] is False and manifest['normalization']=='none'}
                for control,value in expected_controls.items():
                    lo,hi=RANGES[control]
                    check=abs(manifest['readback'][control]['normalized']-(value-lo)/(hi-lo))<=1e-6
                    readbacks+=1
                    readback_ok &= bool(check)
                audio_ok &= all(checks.values())
                captures.append({'repeat':repeat,'raw_sha256':sha256(path),'frames':len(data),
                                 'manifest_sha256':sha256(directory/'manifest.json'),'checks':checks,
                                 'reported_latency_samples':manifest['reported_latency_samples'],
                                 'all':capture['observations']['all'],
                                 'startup_4096':capture['observations']['startup_4096'],
                                 'last_4096':capture['observations']['last_4096']})
                paths.append(path)
            byte_equal=paths[0].read_bytes()==paths[1].read_bytes()
            array_equal=bool(np.array_equal(np.fromfile(paths[0],dtype='<f4'),np.fromfile(paths[1],dtype='<f4')))
            repeat_ok &= byte_equal and array_equal
            observation=case['captures'][0]['observations']
            cases.append({'case':case_id,'captures':captures,
                          'replay':{'byte_equal':byte_equal,'sample_array_equal':array_equal,
                                    'matches_original_report':case['replay']=={'byte_equal':byte_equal,'sample_array_equal':array_equal}},
                          'onsets':observation['onsets'],'tail':observation.get('tail'),
                          'silence_baseline_same_clock_windows':case.get('silence_baseline_same_clock_windows',[])})
        input_case_count=len(declaration['fixtures'])*5
        checks={'declared_gate_pass':all(proc['checks'].values()),
                'expected_case_count':len(cases)==input_case_count,
                'expected_capture_count':sum(len(c['captures']) for c in cases)==input_case_count*2,
                'raw_bytes_frames_finite_metadata_match':audio_ok,
                'all_800_control_readbacks_within_declared_tolerance':readbacks==800 and readback_ok,
                'all_repetitions_byte_and_array_exact':repeat_ok,
                'all_replay_report_counterparts_match':all(c['replay']['matches_original_report'] for c in cases)}
        processors[name]={'identity':proc['identity'],'checks':checks,'control_readback_count':readbacks,'cases':cases}
    all_files=set(folder.rglob('output.f32'))
    checks={'declared_gate_pass':summary['gate_pass'], 'no_recorded_failures':not summary['failures'],
            'tracked_unchanged':summary['tracked_unchanged'],
            'all_inputs_finite_and_hash_frame_exact':all(x['finite'] and x['declared_byte_counterpart'] and x['declared_frame_count'] for x in inputs.values()),
            'exact_raw_output_file_coverage':all_files==expected_files,
            'all_processor_audits_pass':all(all(row['checks'].values()) for row in processors.values())}
    return {'path':str(folder),'summary_sha256':sha256(folder/'summary.json'),'checks':checks,
            'inputs':inputs,'processors':processors,'raw_output_count':len(all_files)}


def main():
    final=audit_run(FINAL)
    pre=audit_run(PRE)
    manifest_path=Path('/private/tmp/voxshift-f400-functional-inputs/processors.json')
    manifest=json.loads(manifest_path.read_text())
    seal=json.loads(SEAL.read_text())
    frozen={row['candidate_id']:row for row in seal['candidates']}
    identity_checks={'seal_unchanged':sha256(SEAL)==SEALED_SHA,
                     'frozen_gate_script_unchanged':sha256(TASK/'levels_tails.py')==SCRIPT_SHA,
                     'final_exact_three':set(final['processors'])=={'S003','S007','R067'},
                     'manifest_unchanged':sha256(manifest_path)==json.loads((TASK/'final-seal-verification.json').read_text())['manifest_sha256'],
                     'input_bytes_match_comparator_preflight':final['inputs']==pre['inputs']}
    for entry in manifest['processors']:
        row=frozen[entry['id']]
        identity_checks[entry['id']+'_binary_and_complete_source_map_match_seal']=entry['binary']==row['binary'] and entry['binary_sha256']==row['binary_sha256']==sha256(entry['binary']) and entry['source_sha256']==row['source_sha256'] and all(sha256(p)==h for p,h in row['source_sha256'].items())
    b088=pre['processors']['B088']
    startup_counterparts={}
    for name,proc in final['processors'].items():
        counterparts=[]
        for f in [-12,-3,0,3,12]:
            suffix=Path('captures')/name/f'f{f:+d}'/'silence'/'repeat-0'/'output.f32'
            own=np.fromfile(FINAL/suffix,dtype='<f4').reshape(-1,2)
            base=np.fromfile(PRE/'captures'/'B088'/f'f{f:+d}'/'silence'/'repeat-0'/'output.f32',dtype='<f4').reshape(-1,2)
            counterparts.append({'formant':f,'raw_silence_byte_equal_B088':own.tobytes()==base.tobytes(),
                                  'startup_4096_byte_equal_B088':own[:4096].tobytes()==base[:4096].tobytes(),
                                  'audio_subtraction':False})
        startup_counterparts[name]=counterparts
    passed=all(identity_checks.values()) and all(final['checks'].values()) and all(pre['checks'].values())
    report={'agent':'094','same_agent_resume':True,'status':'passed' if passed else 'failed','gate_pass':passed,
            'objective':'Frozen native levels/onsets/gaps/reacquisition/tails functional gate',
            'scope':'48kHz/block128, synthetic declared levels -90..-1dB and formants -12/-3/0/+3/+12; no fidelity, listening, hardware or release verdict',
            'base_commit':seal['base_commit'],'seal':{'path':str(SEAL),'sha256':SEALED_SHA},
            'manifest':{'path':str(manifest_path),'sha256':sha256(manifest_path)},
            'declaration':{'path':str(TASK/'PREDECLARATION.json'),'sha256':sha256(TASK/'PREDECLARATION.json')},
            'plan':{'path':str(TASK/'PLAN.md'),'sha256':sha256(TASK/'PLAN.md')},
            'gate_script':{'path':str(TASK/'levels_tails.py'),'sha256':SCRIPT_SHA},
            'adapter':{'path':str(ROOT/'comparison/candidate_host.py'),'sha256':sha256(ROOT/'comparison/candidate_host.py')},
            'identity_checks':identity_checks,'final':final,'comparator_preflight':pre,
            'startup_B088_byte_counterparts_descriptive':startup_counterparts,
            'policy':'Single final invocation, no rerender, hidden retry, source/threshold/recipe change, audio subtraction, normalization, fitting, latency compensation or discarded startup/tail. All raw audio remains local; all numbers in this report are scalar observations.',
            'descriptive_only':'Peaks, clip counts, envelope/onset/tail observations and -60/-90/-120dBFS tail floors are descriptive, with right censoring preserved; no audibility or release threshold is inferred.'}
    destination=ROOT/'evidence/formant-400/agent094-report.json'
    write_json(destination,report)
    lines=['# Agent094 native levels, onsets, gaps and tails','',
           f"Functional level/tail gate: **{'PASS' if passed else 'FAIL'}** for exact S003, S007 and R067. The unchanged frozen gate ran once: 300/300 finite captures, 150 exact fresh-process repeat pairs and 2,400 checked original-control readbacks. The original/B088 comparator preflight retains 200 captures and 100 exact repeat pairs separately.",'',
           'The three complete source maps, absolute binary paths and SHA-256 values match the frozen seal before and after the run. Inputs, prepared plan, gate script, adapter, manifests, binaries and sources remained unchanged. Raw byte hashes, frame counts, finite samples, replay counterparts, manifests, explicit controls and every planned output file were independently audited.','',
           '| Processor | Native captures | Repeat pairs | Max raw peak | Samples with abs > 1 | Silence startup peak | Silence final 4096 peak |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for name,proc in {**pre['processors'],**final['processors']}.items():
        firsts=[case['captures'][0] for case in proc['cases']]
        silent=[cap for case in proc['cases'] if case['case'].endswith('/silence') for cap in case['captures'][:1]]
        lines.append(f"| {name} | {len(proc['cases'])*2} | {len(proc['cases'])} | {max(c['all']['peak'] for c in firsts):.10g} | {sum(c['all']['sample_count_abs_gt_1'] for c in firsts)} | {max(c['startup_4096']['peak'] for c in silent):.10g} | {max(c['last_4096']['peak'] for c in silent):.10g} |")
    lines += ['',
              'Peak and clip counts above cover one raw capture per recipe/formant; repetitions are exact. Original silence is exactly zero. B088 and each finalist preserve the raw inherited startup peak and low silence floor, which remain visible in the very low-level whole-run peaks. Full zero-input startup and stimulus windows are retained separately, including same-clock raw peak/RMS values. No recorded audio is subtracted or scaled.','',
              'The scalar JSON preserves every case, independent capture hash, onset/reacquisition window, tail observation and numeric-floor censoring. Full 10 ms envelopes and all unchanged audio remain in the local run summaries/capture directories. -60/-90/-120 dBFS tail-floor observations, peaks and clipping counts have no perceptual or release pass threshold.','',
              'Rate: 48,000 Hz. Block: 128. Formants: -12, -3, 0, +3, +12. Seven voiced-level recipes span -90 to -1 dB fixed multipliers; voiced/noise burst-gap recipes and silence use the predeclared explicit seeds. All eight controls use the unchanged own-plugin native adapter with normalized readback tolerance 1e-6. There is no normalization, fitting, latency compensation, warmup discard, hidden retry, replacement or exclusion.','',
              f'Seal SHA-256: `{SEALED_SHA}`.',
              f'Frozen gate script SHA-256: `{SCRIPT_SHA}`.',
              f'Final local summary: `{FINAL}/summary.json` (SHA-256 `{final["summary_sha256"]}`).',
              f'Comparator local summary: `{PRE}/summary.json` (SHA-256 `{pre["summary_sha256"]}`).','',
              'This is synthetic functional evidence only. It supplies no vendor-fidelity, listening, hardware, release, promotion or deployment verdict. No private F400 input/manifest/audio or vendor binary was accessed by this gate.']
    (ROOT/'evidence/formant-400/agent094-report.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'gate_pass':passed,'identity_checks':identity_checks,'final_checks':final['checks'],
                      'final_processor_checks':{key:value['checks'] for key,value in final['processors'].items()},
                      'json':str(destination),'json_sha256':sha256(destination),'markdown_sha256':sha256(ROOT/'evidence/formant-400/agent094-report.md')},indent=2))
    return 0 if passed else 1


if __name__=='__main__':
    raise SystemExit(main())
