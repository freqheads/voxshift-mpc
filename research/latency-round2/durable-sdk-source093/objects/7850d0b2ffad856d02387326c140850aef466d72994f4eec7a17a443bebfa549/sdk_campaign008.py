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
ROOT = Path('/private/tmp/voxshift-latency2/root/sdk-build012')
DRIVER = ROOT/'freeze/driver.py'
BUILD = Path('/private/tmp/voxshift-latency2/root/sdk-build001/build-final012/build.json')
Q = Path('/private/tmp/voxshift-latency2/workers/084/FINAL-QUALITY.json')
Q_SHA = '0524e46b23dcfc5226d6ec325ac9ffd727e134428cfa7fa14ff06315195c3c7a'
PIN = '2eee12f04f6883c447615d6c4f16ecaf4d028ac7'
ENGINE = '388c65b52187d03644cc6e34c69d819ad1f5c2176f1494ffdc9cf972558e225f'
PRIMARY = ['44100-128-harmonic65', '44100-128-harmonic110']
COMPARISONS = {'exact-soa':{'reference':'final-original','candidate':'final-exact-soa'},'approx-soa':{'reference':'final-original','candidate':'final-approx-soa'},'approx-twosum':{'reference':'final-original','candidate':'final-approx-twosum'}}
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
    if sha256(Q)!=Q_SHA:raise ValueError('084 final quality receipt changed')
    q=read(Q);cohort=q['cohort'];exact=q['unfiltered_pair_exact_counts']
    if not (q['completed'] and q['pass'] and cohort['complete']
      and cohort['case_quartets']==250 and cohort['actual_core_captures']==1000
      and cohort['policy_failures']==0 and cohort['thresholds_offsets_fits_masks_supports_unchanged']
      and q['actual_engine_sizes']=={'0':[3011864],'1':[3011912],'2':[3011912],'3':[3011848]}
      and q['failed_unchanged_quality_gates']==[]):raise ValueError('084 finite quality/layout scope differs')
    if set(exact)!={'0-1','0-2','0-3','1-2','1-3','2-3'}:raise ValueError('084 pair coverage differs')
    for pair,e in exact.items():
      if not(e['output_bytes_exact']==250 and e['all_ten_stems_bytes_exact']==250
        and e['complete_snapshots_exact']==250
        and e['serialized_diagnostics_bytes_exact']==(250 if pair=='1-2' else 0)
        and e['parsed_diagnostics_exact']==(250 if pair=='1-2' else 0)):
          raise ValueError('084 unfiltered descriptive scope differs')
    artifacts={}
    def collect(node):
      if isinstance(node,dict):
        if isinstance(node.get('path'),str) and isinstance(node.get('sha256'),str):
          path,digest=node['path'],node['sha256']
          if path in artifacts and artifacts[path]!=digest:raise ValueError('Conflicting artifact binding')
          artifacts[path]=digest
        for value in node.values():collect(value)
      elif isinstance(node,list):
        for value in node:collect(value)
    collect(q)
    for path,digest in artifacts.items():
      if sha256(path)!=digest:raise ValueError('084 frozen receipt changed: '+path)
    built,protocol=driver.verify_build(BUILD)
    if built['dsp_lab']['source_commit']!=PIN:raise ValueError('SDK published21 pin differs')
    names=['final-original','final-exact-soa','final-approx-soa','final-approx-twosum']
    for i,name in enumerate(names):
      declared=protocol['variants'][name]['declared_research']
      if any(declared['plugin_headers_sha256'][k]!=v for k,v in q['source_hashes'].items() if k.endswith('.h')):
        raise ValueError('SDK consumer source differs from084')
      expected={**q['fixed_selectors'],**q['composition_selectors'][str(i)],
        'VOXSHIFT_RUNTIME_PROFILE':3,'VOXSHIFT_STUDIO_RENDERER':0,'VOXSHIFT_GUIDED_STEREO_RENDERER':0,
        'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT':1,'VOXSHIFT_RESEARCH_CACHED_READ_SESSION':1,
        'VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT':0,'VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC':0}
      for target in ('native','arm64'):
        evidence=built['compile_evidence'][target][name]
        for header,record in evidence['selected_shared_headers'].items():
          if q['shared_header_hashes'].get(header)!=record['sha256']:
            raise ValueError('SDK shared header differs from084: '+header)
        if any(evidence['macros'].get(k)!=str(v)for k,v in expected.items()):
          raise ValueError('Actual SDK compiled selector differs')
        if not {'runtime_cached_power9_history.hpp','runtime_power9_fir.hpp','runtime_pitch_neumaier.hpp'}.issubset(evidence['selected_shared_headers']):
          raise ValueError('Required selected shared header missing')
    return {'quality':identity(Q),'quality_inputs':[{'path':p,'sha256':h}for p,h in sorted(artifacts.items())],
      'build':identity(BUILD),'build_driver':identity(DRIVER),'source_header_sha256':ENGINE,
      'published_pin':PIN,'shared_headers_match_frozen_cohort':q['shared_header_hashes'],
      'declared_engine_layout_deltas_bytes':[0,48,48,-16],
      'scope':'084250quartets1000captures;6pairs output/10stems/snapshotsexact250. RawdiagONLYengine_bytes;1-2rawdiagexact250. Naturalonly;triangularweightsinactive.082roundtripremoval approximate,detachedmodelstatedifferencesretained;eligibleNaturalbypasses083. LastvariantTwoSum/eager alsochangesupdatepolicy fromdeferred8. Sameoutputqueue/history/density. ActualmachineOWN/CROSS beforetiming; nearestsetup/postprocessingquerydoesnotprovearbitraryhostthreadFENVlifetime. Noresponse/physicaldelay/admissionclaim.'}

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
