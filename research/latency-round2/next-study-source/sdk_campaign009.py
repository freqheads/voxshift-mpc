"""Round2 plugin-specific quality/plan binding for the existing SDK study.

The frozen build adapter, SDK transport, generated fixture, DSP Lab metrics,
paired runner and unfiltered timing records are reused unchanged. This file
supplies the NEW composition's explicit quality and primary/all61 cohort policy.
No timing begins without the separate root-issued quiet-window authorization.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse
import importlib.util
import json
import sys
import time
from dsp_lab.benchmark import paired_order
from dsp_lab.provenance import sha256, write_json

OWN = Path(__file__).resolve()
ROOT = Path('/private/tmp/voxshift-latency2/root/sdk-build013')
DRIVER = ROOT/'freeze/driver.py'
BUILD = Path('/private/tmp/voxshift-latency2/root/sdk-build001/build-next013/build.json')
Q = Path('/private/tmp/voxshift-latency2/workers/100/FINAL-QUALITY.json')
Q_SHA = '8d5029c1981dea69cb0a20ae75dcd6c76c04e56b827064d75552b56ac4e37a7b'
PIN = '95f53805efe73e0b6058492df14a5d1f84de9f54'
ENGINE = '4969165b1f634e164f1823e77c8d0690b75a8c396588c00c1aab896672e75d6b'
PRIMARY = ['44100-128-harmonic65', '44100-128-harmonic110']
COMPARISONS = {'compact-divide':{'reference':'next-original','candidate':'next-compact-divide'},'compact-divide-exp':{'reference':'next-original','candidate':'next-compact-divide-exp'}}
STUDY_DRIVER_SHA = sha256(DRIVER)

def read(path):
    return json.loads(Path(path).read_text())

def identity(path):
    return {'path': str(path), 'sha256': sha256(path)}

spec = importlib.util.spec_from_file_location('round2_frozen_sdk_adapter', DRIVER)
driver = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = driver
spec.loader.exec_module(driver)

def quality_binding():
    if sha256(Q)!=Q_SHA:raise ValueError('100 combined quality receipt changed')
    q=read(Q);c=q['cohort'];e=q['unfiltered_pair_exact_counts']
    if not(q['completed'] and q['pass'] and c['complete'] and c['case_triplets']==250
       and c['actual_core_captures']==750 and c['policy_failures']==0
       and c['thresholds_offsets_fits_masks_supports_seeds_order_unchanged']
       and c['baseline_allnew0_exact084_variant2']==250
       and q['actual_engine_sizes']=={'0':[3011912],'1':[3012312],'2':[3012312]}):
        raise ValueError('100 finite complete quality/layout differs')
    expected_counts={'0-1':(249,249,250,0),'0-2':(48,44,144,0),'1-2':(48,44,144,144)}
    if set(e)!=set(expected_counts):raise ValueError('100 comparison coverage differs')
    for pair,(out,stems,snaps,diag) in expected_counts.items():
        r=e[pair]
        if not(r['output_bytes_exact']==out and r['all_ten_stems_bytes_exact']==stems
           and r['complete_snapshots_exact']==snaps and r['serialized_diagnostics_bytes_exact']==diag
           and r['parsed_diagnostics_exact']==diag):raise ValueError('100 exactness scope differs')
    # Named safe current receipts only. Never traverse excluded historical payloads.
    receipts=[q[k] for k in ('source_freeze','summary','build','freeze','gates','integration_patch','safe_numeric_projection')]
    receipts+=q['case_receipts']
    receipts+=list(q['preflight'].values())
    for r in receipts:
        if sha256(r['path'])!=r['sha256']:raise ValueError('100 named safe receipt changed')
    built,protocol=driver.verify_build(BUILD)
    if built['dsp_lab']['source_commit']!=PIN:raise ValueError('SDK published22 pin differs')
    names=['next-original','next-compact-divide','next-compact-divide-exp']
    if list(protocol['variants'])!=names:raise ValueError('013 variant order differs')
    for i,name in enumerate(names):
        declared=protocol['variants'][name]['declared_research']
        if any(declared['plugin_headers_sha256'][k]!=v for k,v in q['source_hashes'].items() if k.endswith('.h')):
            raise ValueError('SDK source differs from100')
        if declared['shared_header_sha256']!=q['shared_header_hashes']:raise ValueError('Published43 headers differ from100')
        expected={**q['fixed_selectors'],**q['composition_selectors'][str(i)],
           'VOXSHIFT_RUNTIME_PROFILE':3,'VOXSHIFT_STUDIO_RENDERER':0,'VOXSHIFT_GUIDED_STEREO_RENDERER':0,
           'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT':1,'VOXSHIFT_RESEARCH_CACHED_READ_SESSION':1,
           'VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT':0,'VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC':0}
        for target in ('native','arm64'):
            evidence=built['compile_evidence'][target][name]
            if any(evidence['macros'].get(k)!=str(v)for k,v in expected.items()):raise ValueError('Actual013 selectors differ')
            for header,record in evidence['selected_shared_headers'].items():
                if q['shared_header_hashes'].get(header)!=record['sha256']:raise ValueError('Actual selected shared header differs')
            required={'runtime_spline.hpp','runtime_pitch_neumaier.hpp','runtime_cached_power9_history.hpp','runtime_power9_fir.hpp'}
            if i==2:required.add('runtime_bounded_exp.hpp')
            if not required.issubset(evidence['selected_shared_headers']):raise ValueError('Selected013 API missing')
    safe=ROOT.parent/'sdk-source013/safe-policy/policy-v1.json'
    if sha256(safe)!='443323c80e1c4440f9c309e6da59ad40c8d195e26e1d74b4a37bbcd3251dc68a':raise ValueError('Safe numeric projection changed')
    return {'quality':identity(Q),'quality_inputs':receipts,'build':identity(BUILD),
      'build_driver':identity(DRIVER),'source_header_sha256':ENGINE,'published_pin':PIN,
      'shared_headers_match_frozen_cohort':q['shared_header_hashes'],'declared_engine_layout_deltas_bytes':[0,400,400],
      'safe_policy_projection':identity(safe),'scope':'100250triplets750captures unchanged gates; baselineexact084bestapproxSoA. Combinedone-dividemax5.82e-11FS, expmax1.192e-7FS. Naturalonly/weightsinactive; samequeue/history/cadence/density. Newdiagnostic-onlypolicyprojection, unsafehistoricalpayloadsexcluded, nothermetichistoricalreplay. ScalarFZ0/1 doesnotreplace actualSDKFZ1CROSS. OWNexact rawoutputs/state everyrun; noresponse/physical/admissionclaim.'}

def expected_cases(protocol, cohort):
    if cohort == 'primary':
        selected = [case for case in protocol['cases'] if case['id'] in PRIMARY]
        if [c['id'] for c in selected] != PRIMARY:
            raise ValueError('Primary source-only cohort differs')
        return selected
    if cohort == 'all61' and len(protocol['cases']) == 61:
        return protocol['cases']
    raise ValueError('Unknown or changed prospective cohort')

def make_plan(args):
    built, protocol = driver.verify_build(BUILD)
    value = {'schema':'voxshift-latency2-sdk-plan-v1', 'status':'ready_awaiting_root_quiet_window',
             'adapter':identity(OWN), 'build':str(BUILD), 'build_sha256':sha256(BUILD),
             'driver_sha256':STUDY_DRIVER_SHA, 'quality':quality_binding(),
             'cohort':args.cohort, 'cases':expected_cases(protocol,args.cohort),
             'pairs':6, 'orders':paired_order(6), 'comparisons':COMPARISONS,
             'protocol':protocol, 'timing_executed':False,
             'explicit_comparison_spec':identity(ROOT/'freeze/comparison-spec.json'),
             'sdk_python_dependencies':built['sdk_python_dependencies'],
             'sdk_import_preflight_sha256':built['sdk_import_preflight_sha256'],
             'root_scope':'User-requested second latency campaign from merged main45f15fa. Fixed44100Hz/128frames; no app/install/priority/governor changes; all outliers retained. Only declared generated diagnostic signals may transfer, never private vocals.'}
    if args.output.exists():
        raise FileExistsError(args.output)
    write_json(args.output,value)
    print(args.output)

def read_plan(path):
    value = read(path)
    built, protocol = driver.verify_build(BUILD)
    if (value.get('schema') != 'voxshift-latency2-sdk-plan-v1'
        or value['adapter'] != identity(OWN) or value['driver_sha256'] != sha256(DRIVER)
        or value['build'] != str(BUILD) or value['build_sha256'] != sha256(BUILD)
        or value['quality'] != quality_binding() or value['protocol'] != protocol
        or value['comparisons'] != COMPARISONS or value['pairs'] != 6
        or value['orders'] != json.loads(json.dumps(paired_order(6)))
        or value['cases'] != expected_cases(protocol,value['cohort'])
        or value['explicit_comparison_spec'] != identity(ROOT/'freeze/comparison-spec.json')
        or value['sdk_python_dependencies'] != built['sdk_python_dependencies']
        or value['sdk_import_preflight_sha256'] != built['sdk_import_preflight_sha256']):
        raise ValueError('Round2 bound plan/source/quality/cohort changed')
    return value,built

def authorize(args):
    read_plan(args.plan)
    if args.output.exists():
        raise FileExistsError(args.output)
    write_json(args.output, {'schema':'voxshift-rolling100-cpu-deadline-authorization-v1',
        'approved':True,'plan_sha256':sha256(args.plan),'target':args.target,
        'host':'192.168.1.20' if args.target=='device' else None,
        'quiet_window':args.quiet_window,'expires_unix':time.time()+600,
        'root_authorization_scope':'Existing user authorization to test lower latency. Root-owned workers paused at safe checkpoints. Generated synthetic diagnostics only; no recordings, install or app restart.'})
    print(args.output)

def run(args):
    driver.read_plan = read_plan
    driver.run(SimpleNamespace(plan=args.plan,authorization=args.authorization,output=args.output,
                              target=args.target,host='192.168.1.20' if args.target=='device' else None))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    p=commands.add_parser('plan');p.add_argument('--cohort',choices=('primary','all61'),required=True);p.add_argument('--output',type=Path,required=True);p.set_defaults(function=make_plan)
    p=commands.add_parser('authorize');p.add_argument('--plan',type=Path,required=True);p.add_argument('--target',choices=('native','device'),required=True);p.add_argument('--quiet-window',required=True);p.add_argument('--output',type=Path,required=True);p.set_defaults(function=authorize)
    p=commands.add_parser('run');p.add_argument('--plan',type=Path,required=True);p.add_argument('--target',choices=('native','device'),required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.set_defaults(function=run)
    args=parser.parse_args();args.function(args)

if __name__=='__main__':main()
