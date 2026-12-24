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
import re
import sys
import time
from dsp_lab.benchmark import paired_order
from dsp_lab.provenance import sha256, write_json

OWN = Path(__file__).resolve()
ROOT = Path('/private/tmp/voxshift-latency2/root/sdk-build014')
DRIVER = ROOT/'freeze/driver.py'
BUILD = Path('/private/tmp/voxshift-latency2/root/sdk-build001/build-memo014/build.json')
Q = Path('/private/tmp/voxshift-latency2/workers/097/memo2/FINAL-QUALITY.json')
Q_SHA = '0aaf817bde43c0d4e9724be198bda543d7af90e35b7192a327c756b8fb374995'
PIN = '14408a8869c6dcfd449c7cda8c153b2607a7a13a'
ENGINE = 'f7561544e2a4fb2ca8a3f9d2a3111faaf1756e553d1803b69478f3112be2ed16'
PRIMARY = ['44100-128-harmonic65', '44100-128-harmonic110']
COMPARISONS = {'memo-exp2':{'reference':'memo-original','candidate':'memo-exp2'},'memo-divide-exp2':{'reference':'memo-original','candidate':'memo-divide-exp2'}}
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
    if not re.fullmatch('[0-9a-f]{40}',PIN):raise ValueError('Root must fill the exact published dev23 pin before use')
    if not re.fullmatch('[0-9a-f]{64}',Q_SHA) or not re.fullmatch('[0-9a-f]{64}',ENGINE):
        raise ValueError('Root must bind PASS097memo2 quality/source before use')
    if sha256(Q)!=Q_SHA:raise ValueError('097memo2 complete quality receipt changed')
    q=read(Q);c=q['cohort'];pairs=q['unfiltered_pair_counts']
    if not(q['completed'] and q['pass'] and c['complete'] and q['baseline0_rawexact100variant2']==250 and c['case_triplets']==250 and c['actual_core_captures']==750
       and c['unchanged_numeric_diagnostic_spectral_quietHF_applicable_harmonic_gates_pass']
       and c['thresholds_supports_normalization_fixtures_order_unchanged']
       and c['offset_samples']==0 and c['fits']=='none'
       and q['source_hashes']['LowLatencyVoiceEngine.h']==ENGINE
       and q['unfiltered_diagnostic_difference_paths']=={'0-1':{'$.engine_bytes':250},'0-2':{'$.engine_bytes':250},'1-2':{}}
       and q['actual_engine_sizes']=={'0':[3012312],'1':[3012360],'2':[3012360]}
       and q['engine_layout_delta_bytes']=={'0':0,'1':48,'2':48}
       and q['complete_snapshot_envelope_profiles']=={'sourceLineNaturalCubic':6000}):
        raise ValueError('097memo2 finite exact core/layout scope differs')
    if set(pairs)!={'0-1','0-2','1-2'}:raise ValueError('097memo2 pair coverage differs')
    for pair,e in pairs.items():
        if not(e['output_bytes_exact']==e['all_ten_stems_bytes_exact']==e['complete_snapshots_exact']==250
           and e['serialized_diagnostics_bytes_exact']==e['parsed_diagnostics_exact']==(250 if pair=='1-2' else 0)):
            raise ValueError('097memo2 complete exactness differs')
    if len(q['source_hashes'])!=14 or len(q['shared_header_hashes'])!=44:raise ValueError('097memo source/header closure differs')
    if set(q['composition_selectors'])!={'0','1','2'} or any(q['composition_selectors'][str(i)]['VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO']!=i for i in range(3)):
        raise ValueError('097memo2 declared memo modes differ')
    # Named safe receipts plus explicit current summary case reports only.
    # Do not recursively follow historical policy/cohort or binary/audio paths.
    receipts=[q[k] for k in ('source_freeze','summary','build','freeze','gates','integration_patch',
       'prior_immutable_memo1_quality','generic_unpublished_header','generic_quality')]
    receipts+=list(q['contracts'].values())
    for item in receipts:
        if sha256(item['path'])!=item['sha256']:raise ValueError('097memo named safe receipt changed')
    summary=read(q['summary']['path'])
    if not(summary['complete'] and summary['pass'] and len(summary['cases'])==250 and summary['actual_captures']==750):
        raise ValueError('097memo case summary differs')
    case_receipts=[]
    for case in summary['cases']:
        if not(case['pass'] and case['actual_captures']==3):raise ValueError('097memo case failed/incomplete')
        item=case['report']
        if sha256(item['path'])!=item['sha256']:raise ValueError('097memo case receipt changed')
        case_receipts.append(item)
    receipts+=case_receipts
    if not all(read(item['path'])['pass'] for item in q['contracts'].values()):raise ValueError('097memo contract gate differs')
    generic=read(q['generic_quality']['path'])
    if not(generic['completed'] and generic['pass']):raise ValueError('Generic memo gate not ready')
    safe=ROOT.parent/'sdk-source014/safe-policy/policy-v1.json'
    safe_sha='443323c80e1c4440f9c309e6da59ad40c8d195e26e1d74b4a37bbcd3251dc68a'
    if sha256(safe)!=safe_sha or q['safe_numeric_projection']['sha256']!=safe_sha:
        raise ValueError('Safe numeric projection changed')
    if not q['safe_numeric_projection']['not_hermetic_historical_replay']:raise ValueError('Diagnostic policy scope differs')
    built,protocol=driver.verify_build(BUILD)
    if built['dsp_lab']['source_commit']!=PIN:raise ValueError('SDK published23 pin differs')
    names=['memo-original','memo-exp2','memo-divide-exp2']
    if list(protocol['variants'])!=names:raise ValueError('014 variant order differs')
    for i,name in enumerate(names):
        declared=protocol['variants'][name]['declared_research']
        if any(declared['plugin_headers_sha256'][k]!=v for k,v in q['source_hashes'].items() if k.endswith('.h')):
            raise ValueError('SDK014 consumer source differs from097memo')
        if declared['shared_header_sha256']!=q['shared_header_hashes']:raise ValueError('Published44 headers differ from097memo')
        expected={**q['fixed_selectors'],**q['composition_selectors'][str(i)],
           'VOXSHIFT_RUNTIME_PROFILE':3,'VOXSHIFT_STUDIO_RENDERER':0,'VOXSHIFT_GUIDED_STEREO_RENDERER':0,
           'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT':1,'VOXSHIFT_RESEARCH_CACHED_READ_SESSION':1,
           'VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT':0,'VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC':0}
        if declared['defines_at_start_of_single_wrapper_tu']!=expected:raise ValueError('Declared014 selectors differ')
        for target in ('native','arm64'):
            evidence=built['compile_evidence'][target][name]
            if any(evidence['macros'].get(k)!=str(v)for k,v in expected.items()):raise ValueError('Actual014 selectors differ')
            for header,record in evidence['selected_shared_headers'].items():
                if q['shared_header_hashes'].get(header)!=record['sha256']:raise ValueError('Actual selected shared header differs')
            required={'runtime_spline.hpp','runtime_pitch_neumaier.hpp','runtime_cached_power9_history.hpp',
               'runtime_power9_fir.hpp','runtime_bounded_exp.hpp'}
            if not required.issubset(evidence['selected_shared_headers']):raise ValueError('Selected014 API missing')
            if ('runtime_exact_unary_cache.hpp' in evidence['selected_shared_headers'])!=(i>0):
                raise ValueError('Exact cache header must be selected only by memo1/2')
    return {'quality':identity(Q),'quality_inputs':receipts,'build':identity(BUILD),
      'build_driver':identity(DRIVER),'source_header_sha256':ENGINE,'published_pin':PIN,
      'shared_headers_match_frozen_cohort':q['shared_header_hashes'],'declared_engine_layout_deltas_bytes':[0,48,48],
      'safe_policy_projection':identity(safe),'scope':'097memo2 250triplets750captures unchangedgates; allthreepairs output/10stems/snapshotsexact250; rawdiag0vs1/2onlyenginebytes+48,1vs2exact250. Baselineexact100variant2(best009all3). Two dedicated24byteowners; mode1exactdivisionargument P/Fexp2memo;mode2exactclampedsemitonesmemo cachesdivision+exp2;originalexpressionsonmisses, unchangedclamp/smoothing/reset/prepare. StableRNE/functioncontext/FPlifetimepromise; errno/FPflags/traps/eventsideeffectsnotreproduced. Naturalonly/weightsinactive; samequeue/history/cadence/density. Newdiagnostic-onlysafeprojection, nothermetichistoricalreplay. ActualSDKFZ1OWN/CROSS beforetiming, fullrawstate/outputidentity eachtimedrun. Noresponse/physical/admissionclaim.'}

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
