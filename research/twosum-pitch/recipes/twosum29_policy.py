"""VoxShift29 exact source/header/definition and reused-owner admission policy."""
from pathlib import Path
import json,math,sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,toolchain
OUT=Path(__file__).resolve().parent
PIN='a565afbbbfeeaeebe193451c12f1a19dc6deb69a'
STUDY='full26_selector4_deferred8_startup1'
MANIFEST=OUT/'preparation-manifest29.json'

def ident(path):
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}
def match(row):
    if ident(row['path'])!={key:row[key] for key in ('path','sha256')}:raise ValueError('Frozen29 source/receipt changed: '+row['path'])
def source_map(root):return {p.name:sha256(p) for p in sorted(Path(root).iterdir()) if p.is_file()}
def check_engine(value,selector,compiled):
    if value.get('schema')!='voxshift29-actual-engine-witness-v1' or value.get('passed') is not True or (value['selector'],value['requested'],value['compiled'],value['storage'],value['update'],value['startup'],value['maximum_pending'])!=(selector,4 if selector==4 else 3,compiled,1,1,1,7):raise ValueError('Actual selected tracker traits differ')
    if value['rate']!=44100 or value['frames']!=11025 or value['latency_samples']!=0 or not value['finite_output'] or any(value[key]<=0 for key in ('pitch_updates','model_updates','target_updates')):raise ValueError('Actual processed engine witness failed')
    if any(value[key]!=0 for key in ('tick_allocations','tick_frees','reset_allocations','reset_frees')):raise ValueError('Actual processing/reset C++ allocation witness failed')
    if any(value[key]!=0 for key in ('model_failures','filter_failures','future_reads','stale_reads')):raise ValueError('Actual processed model/read witness failed')
    if not all(math.isfinite(value[key]) for key in ('model_gain_l','model_gain_r')):raise ValueError('Actual model gains nonfinite')
    if value.get('forced_allocation_control'):raise ValueError('Fault control is not positive engine admission')

def owners(binding):
    reference=json.loads((OUT/'completed-owner-receipts29.json').read_text())
    for row in reference.values():match(row)
    closure=json.loads(Path(reference['consumer_correctness_closure']['path']).read_text())
    if closure.get('schema')!='voxshift-twosum29-consumer-correctness-closure-v1' or closure.get('status')!='passed_declared_final_guardfix01_correctness_cohort' or closure['package29']!=binding['dsp_lab'] or closure['source14_postcheck']['hashes']!=binding['source_files']['candidate'] or closure['source14_postcheck']['exact'] is not True:raise ValueError('Exact final source29 owner correctness closure required')
    match(closure['source_binding']);owner_binding=json.loads(Path(closure['source_binding']['path']).read_text())
    if owner_binding['source_files']['actual29']!=binding['source_files']['candidate']:raise ValueError('Owner compiled source14 mismatch')
    for phase,row in closure['processes'].items():
        match(row['process']);match(row['log']);process=json.loads(Path(row['process']['path']).read_text())
        if row['returncode']!=0 or process['returncode']!=0 or process['source_binding']!=closure['source_binding'] or process['log']!=row['log']:raise ValueError('Actual exit-zero exact-source owner process required')
        if 'result' in row:
            match(row['result']);result=json.loads(Path(row['result']['path']).read_text())
            if result.get('passed') is not True or result.get('status')!='passed_declared_correctness_stage' or result['input_binding']!=closure['source_binding'] or result['package']!=binding['dsp_lab']:raise ValueError('Matching positive owner JSON required')
    if closure['guard_matrix']['cases']!=14 or closure['guard_matrix']['rejections']!=12 or not closure['guard_matrix']['new4_startup0_Studio_GUIDED_profiles0_to2_unknown5_and_fp_assumptions_rejected']:raise ValueError('Complete public-entry guard matrix required')
    for policy in ('default','off'):
        pair=closure['actual_processed_engine_witness'][policy]
        check_engine(pair['reference'],2,1);check_engine(pair['candidate'],4,2)
        for key in ('actual_member_tracker_size','actual_member_tracker_align','RealtimeEngine_size','RealtimeEngine_align'):
            if pair['reference'][key]!=pair['candidate'][key]:raise ValueError('Actual native old2/new4 layout differs')
    fault=closure['allocation_fault_control']
    if fault['actual_returncode']!=23 or fault['functional']['passed'] is not False or any(fault['functional'][key]<=0 for key in ('tick_allocations','tick_frees','reset_allocations','reset_frees')):raise ValueError('Retained positive allocation-fault control required')
    for name,key in (('engine29.cpp','engine_fixture'),('realtime_lifecycle_probe.cpp','borrowed_lifecycle_fixture')):
        match(closure[key])
        if closure[key]['sha256']!=binding['fixtures'][name]['sha256']:raise ValueError('Reused actual-member witness source changed')
    studio=json.loads(Path(reference['Studio29_guardfix01']['path']).read_text())
    if studio.get('schema')!='voxshift-studio-shared29-guardfix01-native-vst3-validation-v1' or studio.get('status')!='passed-final-guardfix01-local-Studio-scopes' or studio['toolchain']!=binding['dsp_lab'] or studio['source14']!=binding['source_files']['candidate']:raise ValueError('Final exact-source Studio29 refresh required')
    host=studio['actual_host']
    if host['command_exit']!=0 or host['json_status']!='passed' or host['methods']!=6 or host['static_cases']!=81 or host['skips'] or host['failures'] or host['errors'] or studio['native27_vs_native29']['exact_cases']!=81:raise ValueError('Actual completed Studio/host preservation receipts required')
    return {'consumer_correctness':reference['consumer_correctness_closure'],'Studio29':reference['Studio29_guardfix01'],'scope':'Reused completed exact-source native guard/default/actual-member and Studio scopes only; not a fresh full20/ARM/CPU/listening admission.'}

def bound():
    b=json.loads((OUT/'source-binding29.json').read_text());package=toolchain()
    if package!=b['dsp_lab'] or package.get('source_commit')!=PIN or package.get('editable_install'):raise ValueError('Use unchanged fresh noneditable immutable published29 environment')
    actual={p.name:sha256(p) for p in sorted((get_include()/'dsp_lab').glob('*.hpp'))}
    if len(actual)!=59 or actual!=b['shared_headers']:raise ValueError('Actual installed59-header closure changed')
    for role,path in b['source_roots'].items():
        if source_map(path)!=b['source_files'][role] or len(b['source_files'][role])!=14:raise ValueError(role+' actual frozen14 changed')
    for row in b['bound_inputs'].values():match(row)
    for row in b['fixtures'].values():match(row)
    match(b['owner_receipts'])
    for name,digest in json.loads(MANIFEST.read_text())['files'].items():
        if sha256(OUT/name)!=digest:raise ValueError('Frozen qualification29 source changed: '+name)
    selected=json.loads((OUT/'composition-definitions29-full.json').read_text())
    if selected!=b['compositions']['full']['definitions'] or len(selected)!=27 or selected['VOXSHIFT_RESEARCH_PITCH_BACKEND']!=4 or selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']!=1:raise ValueError('Exact27 full26 selector4/startup1 composition required')
    if {'VOXSHIFT_RESEARCH_FINITE_RENDER_FFT','VOXSHIFT_RESEARCH_RENDER_FFT_BANK'}&set(selected):raise ValueError('Rejected28 render flags are absent, never combined with29')
    old=dict(selected,VOXSHIFT_RESEARCH_PITCH_BACKEND=2)
    if old!=json.loads(Path(b['bound_inputs']['full26_definitions']['path']).read_text())['compositions']['full']['definitions']:raise ValueError('Only full26 backend2-to4 selector may differ')
    owners(b)
    return b,package


def arm_authorization(row):
    match(row);auth=json.loads(Path(row['path']).read_text())
    if auth.get('schema')!='voxshift-twosum29-root-arm-research-execution-v1' or auth.get('approved') is not True or auth.get('source_manifest')!=ident(MANIFEST):raise ValueError('Separate exact root ARM authorization required')
    native=auth['native_admission'];match(native);result=json.loads(Path(native['path']).read_text())
    if result.get('schema')!='voxshift-twosum29-admission-v1' or result.get('study')!=STUDY or result.get('target')!='native' or result.get('full60_quality_pitch_bridge_gate_pass') is not True or result.get('complete_ARM_callback_gate_pass') is not False or result.get('source_process')!=ident(OUT/'process-native-preflights29.json'):raise ValueError('Matching fresh native-only admission required before ARM')
    process=json.loads(Path(result['source_process']['path']).read_text())
    if process.get('returncode')!=0 or process.get('execution_binding')!=ident(OUT/'execution-binding29.json') or process.get('artifact')!=result['summary']:raise ValueError('Actual matching native exit-zero process required')
    match(result['summary'])
    return auth

def arm_witness_receipt(authorization):
    path=OUT/'arm-witness29.json';value=json.loads(path.read_text())
    binding=json.loads((OUT/'source-binding29.json').read_text())
    if value.get('schema')!='voxshift-twosum29-actual-arm-witness-v1' or value.get('passed') is not True or value.get('status')!='passed_actual_source_bound_ARM_member_witness' or value.get('dsp_lab')!=binding['dsp_lab'] or value.get('source_binding')!=ident(OUT/'source-binding29.json') or value.get('authorization')!=authorization or value.get('build')!=ident(OUT/'arm-witness-build29.json') or value.get('architecture')!='aarch64' or value.get('cleanup')!='Exact owned witness binaries and empty directory removed' or set(value['runs'])!={'2','4'}:raise ValueError('Positive actual source-bound ARM member witness required')
    process=json.loads((OUT/'process-arm-witness29.json').read_text())
    if process.get('schema')!='voxshift-twosum29-process-exit-v1' or process.get('study')!=STUDY or process.get('returncode')!=0 or process.get('execution_binding')!=ident(OUT/'execution-binding29.json') or process.get('artifact')!=ident(path) or process.get('argv')!=[sys.executable,str(OUT/'run_arm_witness29.py'),'--root-authorization',authorization['path']]:raise ValueError('Actual matching ARM witness exit-zero process required')
    match(process['log'])
    for selector in (2,4):
        row=value['runs'][str(selector)]
        if row['returncode']!=0 or row['output_bytes']!=11025*2*4 or len(row['output_sha256'])!=64:raise ValueError('Complete actual ARM witness stream required')
        check_engine(row['functional'],selector,1 if selector==2 else 2)
    for key in ('actual_member_tracker_size','actual_member_tracker_align','RealtimeEngine_size','RealtimeEngine_align'):
        if value['runs']['2']['functional'][key]!=value['runs']['4']['functional'][key]:raise ValueError('Observed actual ARM old2/new4 layout differs')
    return ident(path)
