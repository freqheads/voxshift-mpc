"""Freeze separate59 source, original failed331 and mandatory future gates."""
from pathlib import Path
import importlib.util, json, math, sys
from dsp_lab.provenance import sha256, toolchain, write_json

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];DROP=ROOT/'evidence/blocked-pitch/dropout42'
OLD=HERE.parent/'target-power58'


def ident(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('Use-I-B')
    spec=importlib.util.spec_from_file_location('candidate59_source',HERE/'generate59.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    baseline=HERE/'baseline/LowLatencyVoiceEngine.h';candidate=HERE/'src/LowLatencyVoiceEngine.h'
    if sha256(baseline)!=g.BASE_SHA or candidate.read_text()!=g.build(baseline.read_text()):raise ValueError('Exact59 source derivative required')
    preserved=[OLD/'src/LowLatencyVoiceEngine.h',OLD/'source-plan.json',OLD/'CONTRACT.md']
    expected=[g.BASE_SHA,'1d334d947a8b4d1c9f3af2e0c0a803902023f8277053270af923249b24906486','15accc460a7eb6465750dbf23941c810410b83ec1fb2be65b7ecd77302e3cb49']
    if [sha256(p) for p in preserved]!=expected:raise ValueError('Preserved58 source/contract changed')
    negative=DROP/'target-power58-broad-adaptive-production-run01/cases/0331-48000.json'
    if sha256(negative)!='d87f94654c15137f721a24832c7329cced5eb5a4b61a895cd904a288dbf59d95':raise ValueError('Original331 witness changed')
    case=json.loads(negative.read_text());broad_path=DROP/'target-power58-broad-plan03/plan.json';broad=json.loads(broad_path.read_text())
    key=json.dumps([48000,'equal-H20',440.,None],separators=(',',':'))
    up=math.nextafter(2.,math.inf);down=math.nextafter(2.,0.)
    alphas=sorted({.5,1.,2.-2.**-12,2.-2.**-24,down,2.,up,2.+2.**-24,2.+2.**-12,3.,4.})
    sweeps=[]
    for energy in (1.e-100,1.,1.e100):
        vector=[dict(sourceAc=(a*a)*energy,targetAc=energy,nominal_requested=a,source_hex=float((a*a)*energy).hex(),target_hex=float(energy).hex()) for a in alphas]
        for order,indices in [('ascending',list(range(len(vector)))),('descending',list(reversed(range(len(vector))))),('alternating',[j for i in range(len(vector)//2) for j in (i,len(vector)-1-i)]+([len(vector)//2] if len(vector)%2 else []))]:
            sweeps.append(dict(total_target_ac=energy,order=order,values=[vector[i] for i in indices]))
    natural_prod=DROP/'target-power58-natural-run01/result.json';natural_off=DROP/'target-power58-natural-completion-run02/result.json'
    plan=dict(schema='voxshift-continuous-cap59-source-plan-v1',status='source_only_no_compile_audio_or_execution',
        recipe=ident(__file__),files=[ident(p) for p in (HERE/'generate59.py',HERE/'CONTRACT.md',baseline,candidate,HERE/'continuous-cap59.patch',
            HERE/'power59_observer.inc',HERE/'reject_old39_observer.cpp',HERE/'accept_nonobserver.cpp',HERE/'accept_observer40.cpp')],
        preserved58=[ident(p) for p in preserved],
        selector=dict(default_OFF=0,old58_negative_control_only=1,REQUIRED59_ON=2,
            required_ON_assignment='settings.targetAcPower58=vox::TargetAcPowerPolicy58::boundedCarrierStereoMax2;',
            required_runtime_assertion='int(settings.targetAcPower58)==2',old_selector1_forbidden_in_eventual_maintained_release=True),
        telemetry=dict(existing_reason_values_unchanged=list(range(10)),capLimited_reason=10,reason_counter_count=11,per_commit_double_columns=40,
            cap_limited_qualified=False,cap_limited_applied_scale=2.,old39column_schema_forbidden=True,
            explicit_version_macro='VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION=1',
            guarded_old_marker='VOXSHIFT_TARGET_POWER58_OBSERVER_API=1',
            rejection_tag='Target_power59_observer_requires_explicit_version1_11counters_40columns',
            old_observer_source=ident(OLD/'observer58.py'),
            source_hazard='Old observer58 declares array<double,39> then pushes EVERY reason counter; unchanged58 has10 and is safe. Source59 has11, so old code would write40 entries before its runtime size check. Header now rejects missing/wrong explicit version BEFORE any body executes.',
            static_asserts=['source59 counter tuple_size==11','source59 enumcount==11','Power59Columns==40==29+11'],
            negative58_support='Explicit independent frozen58 branch checks10 counters and appends impossible-cap count0 in new40column output'),
        syntax_only_controls=[dict(source=ident(HERE/'reject_old39_observer.cpp'),expected='compile rejection with explicit source59 schema/version tag'),
            dict(source=ident(HERE/'accept_nonobserver.cpp'),expected='compile success without observer/version macros'),
            dict(source=ident(HERE/'accept_observer40.cpp'),expected='compile success with explicitversion1/11counters/40columns static asserts')],
        formula=dict(valid='applied=min(2,sqrt(Es/Et)) with same masked stereo Es/Et and normal positive finite energies+ratio',
            invalid='Exact alpha1 +prior reason; normal/zero/subnormal/overflow guards unchanged',
            DC='Exact unchanged coefficient0',proportional='P==F exact bypass',no_output_limiter_or_smoothing=True),
        boundary_sweeps=sweeps,stereo_balances=[[1.,1.],[1.,0.],[0.,1.],[1.,.7],[1.,-.7]],
        boundary_gates=dict(applied_monotone_and_nonexpansive='absolute(appliedDelta)<=absolute(actualRequestedDelta)+16*epsilon(double)*max(1,abs(requested endpoints))',
            desired_over2='Exact applied2, reason10, qualifiedfalse, neveralpha1 for valid normal inputs',
            desired_exact2='Matched reason3, qualifiedtrue, exact applied2',
            desired_below2='Original58 matched scalar unchanged, exact energy gate retained',
            compare_actual_computed_requested_not_nominal=True,include_capLimited_unqualified_valid_rows_in_continuity=True,
            no_fitted_epsilon_hysteresis_attack_or_threshold=True),
        required_old_numerical_controls=['quiet','source-zero','target-zero','nonfinite','subnormal-energy','subnormal-ratio','ratio-overflow','ratio-underflow','P==F','DC','stereo','second-channel-DC65-transaction'],
        original331=dict(case=ident(negative),plan=ident(broad_path),metrics=ident(OLD/'broad58_metrics.py'),probe=ident(OLD/'broad58_probe.cpp'),
            ordinal=331,rate=48000,recipe=case['recipe'],input= broad['fixture_hashes'][key],
            frames=55200,analysis_start=21600,analysis_stop=45600,
            negative_witnesses={name:{k:r[k] for k in ('PCM_sha256','protected_sha256','trace_sha256','source_tables_sha256')} for name,r in case['roles'].items()},
            original_odd_grid_leakage_gate_dBr=-30.,original_pitch_error_cents=25.,
            requirements=['Regenerate inputhash exact','Reproduce literal+failed58 outputhashes exact','No source/gate/phase/gain/firstengagement changes','59ON must pass unchanged calibrated leakagegate','Retain alpha/reason/caplimited energy deficits for everycommit'],
            missing_historical_per_update_Es_Et='Unavailable; never reconstructed from historical matchedalpha as exact sums'),
        full04_06=dict(production58=ident(natural_prod),off58=ident(natural_off),fixtures=['splice-04','splice-06'],
            requirement='59 selector2 ON complete paddedPCM bytes EXACT completed58 ON for BOTH FP policies before audition conclusions cantransfer',
            preserve_all_startup_body_tails_controls=True,all_entry_context_samples=882,read_listening_keys=False),
        supported_paths=broad['stages'],tools=toolchain(),runtime_source_commit=broad['runtime_source_commit'],header_inventory=broad['header_inventory'],flags=broad['flags'],
        pending_separate=['original276broad','Drive15Mix55','Drive15Mix100','actualSDKmapping+PCMbridge','loadedprojectCPU','ARMproducthost','humanlistening'],
        no59_results_exist=True,run_requires_reviewed_prospective_adapter=True,no_live_edits=True,no_device=True,no_key_reads=True)
    write_json(HERE/'source-plan.json',plan);print(json.dumps(ident(HERE/'source-plan.json')))


if __name__=='__main__':main()
