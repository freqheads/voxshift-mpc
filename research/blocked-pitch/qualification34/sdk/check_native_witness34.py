"""Read-only native witness receipt check; never starts a witness or compiler."""
import importlib.util
import json
from pathlib import Path
import sys
from dsp_lab.provenance import write_json

OUT=Path(__file__).resolve().parent


def main():
    if sys.argv[1:]!=['--root-authorized-check-only']: raise SystemExit('Explicit receipt-check invocation required')
    spec=importlib.util.spec_from_file_location('blocked34_native_witness_checks',OUT/'run_native_witness34.py')
    runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
    ident,require=runner.ident,runner.require
    result_path=OUT/'native-witness-results34/summary.json';check_path=result_path.with_name('check.json')
    if check_path.exists(): raise FileExistsError(check_path)
    record={'schema':'voxshift-blocked34-native-witness-receipt-check-v1','status':'checking','pass':False,
        'checker':ident(__file__),'summary':ident(result_path),'scope':'Receipt/artifact check only; no witness, compiler, audio, CPU or device process.'}
    try:
        plan=json.loads((OUT/'native-witness-plan34.json').read_text());summary=json.loads(result_path.read_text())
        require(summary['schema']=='voxshift-blocked34-native-witness-run-v1' and summary['status']=='completed_native_witness_only' and
            summary['target']=='native' and summary['pass'] and summary['cleanup_passed'] and summary['finalized_after_cleanup'],'Completed native-only receipt required')
        require(summary['plan']==ident(OUT/'native-witness-plan34.json') and summary['driver']==ident(OUT/'run_native_witness34.py') and
            summary['native_source_freeze']==ident(OUT/'native-witness-source-freeze-sha256.txt'),'Actual native source binding differs')
        for line in (OUT/'native-witness-source-freeze-sha256.txt').read_text().splitlines():
            digest,relative=line.split('  ',1);require(ident(OUT/relative)['sha256']==digest,'Actual frozen native source differs')
        require(summary['before']==summary['after']==runner.bind(plan) and summary['bindings_unchanged'] and
            summary['source_context']==summary['source_context_after'],'Native binary/source/runtime binding differs')
        calibration=summary['numeric_calibration'];require(ident(calibration['path'])=={k:calibration[k] for k in ('path','sha256')},'Numeric calibration identity changed')
        calibrated=json.loads(Path(calibration['path']).read_text())
        require(calibration['pass'] and calibrated['pass'] and len(calibrated['controls'])==8 and all(x['correct_outcome'] for x in calibrated['controls']),'Existing numeric calibration failed')
        require(set(summary['normal_rows'])==set(plan['normal_row_keys']) and set(summary['forced_controls'])==set(plan['forced_control_keys']),'Native run-key inventory differs')
        actual_runs=0
        for forced,rows in ((False,summary['normal_rows']),(True,summary['forced_controls'])):
            for key,row in rows.items():
                binary=summary['before']['binaries'][key+'-native']
                require(row['pass'] and row['binary']==binary['binary'] and row['compiled_receipt']==binary['compiled_receipt'] and
                    len(row['runs'])==(1 if forced else 2),'Native role/compiled binary identity differs')
                for run in row['runs']:
                    actual_runs+=1;require(run['argv']==run['actual_completed_process_args']==[binary['binary']['path']] and
                        run['returncode']==(23 if forced else 0) and run['binary']==binary['binary'] and run['compiled_receipt']==binary['compiled_receipt'],
                        'Actual native child argv/exit/binary differs')
                    require(run['scratch_removed'] and run['stdout_before_cleanup']['bytes']==441000 and run['finite_shape']==[11025,10] and
                        run['diagnostic_gate_pass'] and not Path(run['stdout_before_cleanup']['path']).exists(),'Complete native output/cleanup receipt differs')
                    require(ident(run['stderr']['path'])==run['stderr'] and Path(run['stderr']['path']).read_text()==run['stderr_text'],'Actual native stderr identity differs')
                    diagnostics=[json.loads(line) for line in run['stderr_text'].splitlines() if line.startswith('{')]
                    require(len(diagnostics)==1 and diagnostics[0]==run['diagnostic'],'Actual native diagnostic JSON differs')
                    runner.check_diagnostic(run['diagnostic'],row['role'],forced)
                if forced:
                    require(row['expected_exit']==23 and row['positive_allocation_control'],'Positive allocation control receipt differs')
                else:
                    require(row['own_replay_all10_bits_exact'] and row['runs'][0]['stdout_before_cleanup']['sha256']==row['runs'][1]['stdout_before_cleanup']['sha256'],'Complete10 native own replay differs')
        require(actual_runs==10,'Exactly10 native child processes required')
        for contraction,comparison in summary['comparisons'].items():
            baseline=summary['normal_rows'][contraction+'-baseline32']['runs'][0]
            candidate=summary['normal_rows'][contraction+'-candidate34']['runs'][0]
            require(comparison['pass'] and comparison['raw_dry_bits_exact'] and baseline['raw_dry_sha256']==candidate['raw_dry_sha256'],'Cross-role raw dry differs')
            require(comparison['cross_role_output_exact_descriptive']==(baseline['output_sha256']==candidate['output_sha256']),'Descriptive output equality receipt differs')
            numeric=comparison['numeric'];require(ident(numeric['path'])=={k:numeric[k] for k in ('path','sha256')},'Frozen numeric result identity differs')
            measured=json.loads(Path(numeric['path']).read_text());require(numeric['pass'] and measured['pass'] and not measured['failures'],'Frozen native numeric gate failed')
            context=comparison['reference_context'];require(ident(context['path'])==context,'Reference context identity differs')
            reference=json.loads(Path(context['path']).read_text())
            require(reference['before_candidate_output_access'] and reference['reference_run']==baseline,'Reference-only context binding differs')
        require(set(summary['comparisons'])==set(plan['contractions']),'Both native contractions required')
        parent_path=OUT/plan['external_parent_process'];parent=json.loads(parent_path.read_text())
        expected=[sys.executable,'-B','-I',str(OUT/'run_native_witness34.py'),'--root-authorized-native-only']
        require(parent['schema']=='voxshift-blocked34-outer-native-witness-process-v1' and parent['attempt']==1 and parent['argv']==expected and
            parent['actual_exec_command_result']['exit_code']==0,'Actual external native parent argv/exit receipt differs')
        record.update(status='passed_native_witness_receipt_check',actual_native_runs=actual_runs,parent_process=ident(parent_path),
            all12_compiled_binaries_bound=True,ARM_binaries_executed=False)
        record['pass']=True
    except BaseException as error:
        record.update(status='failed_native_witness_receipt_check',error=repr(error));raise
    finally: write_json(check_path,record)
    print(check_path)


if __name__=='__main__': main()
