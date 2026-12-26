"""Metadata/source-only completion audit; never opens generated audio."""
from pathlib import Path
import collections
import hashlib
import importlib.util
import json
import math
import shlex

import numpy as np
from dsp_lab.provenance import ArtifactSnapshot, sha256, write_json

HERE=Path(__file__).resolve().parent
OUT=HERE/'native35'


def main():
    report={'schema':'voxshift-practical35-native-completion-metadata-audit-v1','checks':{},'counts':{}}
    def check(name,value):report['checks'][name]=bool(value)
    with ArtifactSnapshot() as view:
        plan=view.read_json(HERE/'plan35-f391.json');summary=view.read_json(OUT/'summary.json')
        parent=view.read_json(HERE/'native-parent-process35-f391.json');build=view.read_json(OUT/'build.json')
        spec=importlib.util.spec_from_file_location('practical35_verification_only',HERE/'practical35.py')
        adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
        check('plan_tools_and_existing_libraries_unchanged',adapter.verify_plan()==plan)
        check('actual_parent_zero_exit_arguments_and_finalized_cleanup',parent['returncode']==0 and parent['argv']==parent['actual_completed_process_args'] and parent['finalized_after_run_case_cleanup'] is True)
        check('actual_native_build_zero_exit_and_binary_identity',build['returncode']==0 and build['argv']==build['actual_args'] and build['binary']['sha256']==summary['native_binary_sha256_before_cleanup'])
        check('completed_unpaced_native_only_and_cleanup',summary['status']=='completed_native_output_oracles_no_elapsed_or_device_admission' and summary['owned_scratch_removed'] is True and summary['native_binary_removed_after_scalar_retention'] is True and not Path(build['binary']['path']).exists())
        expected={(case['id'],role) for case in plan['cases'] for role in ('reference','candidate')}
        actual={(row['case']['id'],row['role']) for row in summary['cases']}
        check('all30_role_cases_and60_capture_records',actual==expected and len(summary['cases'])==30 and len(list(OUT.glob('*-own*.json')))==60)
        capture_count=callback_rows=cost_misses=0;contracts=fp_ok=controls_ok=timing_ok=events_ok=True
        fresh=collections.defaultdict(set);details=[]
        lo=[-24,-12,-12,0,0,0,0,0];hi=[12,12,12,1,2,100,100,1]
        control_names=['Output','Pitch','Formant','Link','Mode','Drive','Mix','Bypass']
        for row in summary['cases']:
            case=row['case'];per=[]
            contracts &= row['own_output_exact'] is True and row['paced_or_elapsed_idle_claim'] is False
            if case['id'].startswith('primary-fresh-'):fresh[row['role']].add(row['output_sha256'])
            for capture in row['metadata']:
                capture_count+=1;check_id=view.identity(capture['path']);contracts &= check_id==capture
                meta=view.read_json(capture['path']);values=np.asarray(meta['rows'],dtype=np.float64)
                expected_rows=case['frames']//128;callback_rows+=len(values)
                contracts &= (meta['status']=='completed' and meta['rate']==44100 and meta['block']==128 and meta['frames']==case['frames'] and meta['in_place'] is True and meta['latency_samples']==0 and meta['paced'] is False and meta['elapsed_idles_enabled'] is False and meta['kind']==case['kind'])
                timing_ok &= values.shape==(expected_rows,12) and np.isfinite(values).all() and bool(np.all(values[:,0]>0)) and bool(np.all(values[:,1]>=0)) and bool(np.array_equal(values[:,4],np.arange(expected_rows)*128)) and not bool(np.any(values[:,5:11])) and bool(np.array_equal(values[:,11],values[:,0]>=128/44100))
                fp=meta['fp_environment'];snapshots=[fp[k] for k in ('setup','prepared','complete')]
                fp_ok &= fp['all_callback_caller_FP_preserved'] is True and all(s['round_to_nearest'] is True for s in snapshots) and len({(s['fpcr_available'],s['fpcr_hex']) for s in snapshots})==1
                expected_controls=[(case['controls'][name]-lo[i])/(hi[i]-lo[i]) for i,name in enumerate(control_names)]
                controls_ok &= all(len(c['normalized'])==8 and all(math.isfinite(x) and abs(x-y)<=1.e-6 for x,y in zip(c['normalized'],expected_controls)) for c in meta['controls'])
                names=[e['name'] for e in meta['events']]
                events_ok &= names[0]=='load_controls_prepare'
                if case['kind']=='transport':events_ok &= names[1:]==['transport_playing_false','transport_playing_true']
                if case['kind']=='idle':events_ok &= names[1:]==['intentional_no_callback_idle']
                if case['kind']=='suspend':events_ok &= names[1:]==['mains_suspend_stop','intentional_no_callback_idle','mains_resume_start']
                misses=int(np.count_nonzero(values[:,11]));cost_misses+=misses
                markers={0}
                if case['pre_frames']:markers.add(case['pre_frames']//128)
                if case['zero_frames']:markers.add((case['pre_frames']+case['zero_frames'])//128)
                per.append({'metadata':capture,'callbacks':len(values),'cost_misses':misses,'max_callback_seconds':float(values[:,0].max()),'transition_callbacks':[{'callback':i,'row':meta['rows'][i]} for i in sorted(markers) if i<len(values)]})
            details.append({'case':case['id'],'role':row['role'],'observations':per})
        check('all_native_shape_rate_block_zero_queue_and_unpaced_contracts',contracts)
        check('all_controls_at_every_checkpoint',controls_ok)
        check('all_outside_callback_FP_contracts',fp_ok)
        check('all_raw_callback_rows_and_unpaced_cadence_NA',timing_ok)
        check('declared_lifecycle_event_sequences',events_ok)
        check('six_fresh_instances_each_role_match_each_other',all(len(fresh[role])==1 for role in ('reference','candidate')))
        dependency=OUT/'native-dependencies.d'
        tokens=shlex.split(dependency.read_text().replace('\\\n',' '))[1:]
        paths=sorted({Path(token).resolve(strict=True) for token in tokens})
        physical={str(path):view.sha256(path) for path in paths}
        benchmark=Path('/private/tmp/voxshift-practical35-pacing/src/dsp_lab/include/dsp_lab/benchmark.hpp')
        installed=Path(plan['shared']['installed_runtime_binding']['path'])
        runtime=view.read_json(installed)
        check('actual_compiled_cadence_and_benchmark_origins',str(Path(plan['shared']['header']['path'])) in physical and physical[plan['shared']['header']['path']]==plan['shared']['header']['sha256'] and str(benchmark) in physical and view.sha256(benchmark)==view.sha256(Path(runtime['include'])/'dsp_lab/benchmark.hpp'))
        write_json(OUT/'compiled-physical-dependencies.json',{'schema':'voxshift-practical35-native-physical-dependencies-v1','dependency_file':view.identity(dependency),'physical_file_sha256':physical,'scope':'Hashes only; header/framework bodies are not copied.'})
        report['counts']={'role_cases':30,'captures':capture_count,'own_replay_pairs':30,'callback_rows':callback_rows,'unpaced_callback_cost_misses_descriptive':cost_misses,'physical_compiled_inputs':len(physical)}
        report['case_timing_details']=details
        report['bindings']={name:view.identity(path) for name,path in {'plan':HERE/'plan35-f391.json','summary':OUT/'summary.json','parent':HERE/'native-parent-process35-f391.json','build':OUT/'build.json'}.items()}
    report['pass']=all(report['checks'].values())
    report['status']='passed_native_output_oracle_metadata_checks' if report['pass'] else 'failed_native_output_oracle_metadata_checks'
    report['limits']=['Live own-output comparisons occurred before workspace cleanup; metadata review does not rerender/recompare removed audio.','Local-development shared cadence/timeout sources are explicit, not a clean published tool package.','Unpaced timing and suppressed elapsed idles are not device cadence/deadline, hardware xrun, audible, actual app Stop/Play or physical-delay acceptance.','Deadline failures are descriptive and did not stop the declared cohort.']
    write_json(OUT/'completion-audit35.json',report)
    print(json.dumps({'status':report['status'],'pass':report['pass'],'checks':len(report['checks']),'failed_checks':[k for k,v in report['checks'].items() if not v],'counts':report['counts']}))
    raise SystemExit(0 if report['pass'] else 1)


if __name__=='__main__':main()
