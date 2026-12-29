"""Independent text-only review checks; no experiment import, compiler or audio."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import re

REPO=Path(__file__).resolve().parents[3]
DROP=Path(__file__).resolve().parent
HERE=DROP/'physical-phase55-consumer01'
OUT=REPO/'evidence/blocked-pitch/dropout42/integrated-phase55-natural-review01'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
def body(text,signature):
    at=text.index(signature);start=text.index('{',at);depth=0
    for end in range(start,len(text)):
        if text[end]=='{':depth+=1
        elif text[end]=='}':
            depth-=1
            if not depth:return text[start:end+1]
    raise ValueError('Unbalanced method body')
def main():
    need(not OUT.exists(),'Fresh independent receipt required')
    plan=HERE/'source-plan.json';need(sha(plan)=='38d242de4287d5e671cb4b33877045e3438c3f0231ac8e82f30daa5165482879','Exact frozen integrated55 plan required')
    p=json.loads(plan.read_text());identities={}
    for k,v in p.items():
        if isinstance(v,dict) and 'path' in v and 'sha256' in v:
            need(sha(v['path'])==v['sha256'],'Frozen source changed: '+k);identities[k]=v['sha256']
    base=Path(p['baseline']['path']).read_text();engine=Path(p['engine']['path']).read_text()
    generator=ast.parse(Path(p['generator']['path']).read_text());fn=next(x for x in generator.body if isinstance(x,ast.FunctionDef) and x.name=='main')
    env={};reconstructed=base;edits=[]
    def value(node):
        if isinstance(node,ast.Constant) and isinstance(node.value,(str,int)):return node.value
        if isinstance(node,ast.Name):return env[node.id]
        if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Add):return value(node.left)+value(node.right)
        raise ValueError('Unexpected source-transform expression')
    for statement in fn.body:
        if isinstance(statement,ast.Assign) and len(statement.targets)==1 and isinstance(statement.targets[0],ast.Name) and statement.targets[0].id=='marker':env['marker']=value(statement.value)
        if isinstance(statement,ast.Expr) and isinstance(statement.value,ast.Call) and isinstance(statement.value.func,ast.Name) and statement.value.func.id=='change':
            args=[value(x) for x in statement.value.args];old,new=args[:2];count=args[2] if len(args)>2 else 1
            need(reconstructed.count(old)==count,'Generator site count changed');reconstructed=reconstructed.replace(old,new);edits.append((old,new,count))
    need(reconstructed==engine and len(edits)==13,'Independent engine text reconstruction failed')
    restored=engine
    for old,new,count in reversed(edits):need(restored.count(new)==count,'Reverse site count changed');restored=restored.replace(new,old)
    need(restored==base,'Reverse engine transformation failed')
    need(''.join(difflib.unified_diff(base.splitlines(True),engine.splitlines(True),fromfile='a/src/LowLatencyVoiceEngine.h',tofile='b/src/LowLatencyVoiceEngine.h'))==Path(p['engine_patch']['path']).read_text(),'Engine patch differs')
    oldPolicy=(DROP/'physical-phase54-consumer01/src/PhysicalPhaseBirth54.h').read_text();policy=Path(p['policy']['path']).read_text()
    need(''.join(difflib.unified_diff(oldPolicy.splitlines(True),policy.splitlines(True),fromfile='a/src/PhysicalPhaseBirth54.h',tofile='b/src/PhysicalPhaseBirth55.h'))==Path(p['policy_patch']['path']).read_text(),'Policy patch differs')
    need(body(oldPolicy,'static Reference reference(')==body(policy,'static Reference referenceStrict('),'Strict54 reference body changed')
    for signature in ['static unsigned sourceLattice(','static bool sameFrequency(','static bool basis(']:need(body(oldPolicy,signature)==body(policy,signature),'Original strict helper changed')
    observer_path=Path(p['observer_generator']['path']);tree=ast.parse(observer_path.read_text())
    need(all(isinstance(x,(ast.Expr,ast.Assign,ast.AugAssign,ast.FunctionDef)) for x in tree.body),'Observer transformer gained top-level work/imports')
    # Only this pure string transformer is evaluated; it cannot compile/render.
    namespace={};exec(compile(tree,str(observer_path),'exec'),namespace)
    before=(DROP/'physical54-observer01/observer54.cpp').read_text();after=namespace['source'](before)
    need(after==Path(p['literal_frozen54_observer_derivative']['path']).read_text(),'Literal observer not exact pure-transform result')
    fields=lambda s:re.findall(r'^\s*X\("([^\"]+)",([^\n]+)\)\s*\\?\s*$',s,re.M)
    original_fields=fields(before);new_fields=fields(after)
    need(len(original_fields)==280 and len(new_fields)==312 and new_fields[:280]==original_fields,'Original280 field names/expressions changed')
    need([x[0] for x in new_fields[280:]]==namespace['FIELDS'],'Appended field order differs')
    checks=dict(all_frozen_identities_exact=True,engine_reconstruction_and_reversal_exact=True,thirteen_unique_edit_sites=True,
        engine_and_policy_patches_exact=True,strict54_reference_and_source_lattice_frequency_basis_bodies_literal=True,
        shared_solver_hash_unchanged=True,actual_full_target_order_scan_before_inverse_in_both_builders=True,
        stereo_table_and_order_metadata_commit_after_complete_validation=True,old_reference_value_snapshot_before_inactive_mutation=True,
        exact_released53_predicate_and_partial_release_preservation=True,stored_source_playback_cap_used_for_Nyquist=True,
        current_common_P_advances_all_actual_target_clocks=True,phase_offset_added_once_and_shared_solver_sign_unchanged=True,
        ordinary_branch_only_after_unrelated_basis=True,strict_nearest_order_margin_over_every_weighted_old_and_new_full_target_order=True,
        missing_full_order_metadata_rejects=True,source_lattice_root_and_stereo_coherence_not_relaxed=True,
        original280_observer_fields_literal=True,appended32_fields_observe_births_without_fixed110=True,old_natural_request_arm_and_metadata_preserved=True)
    record=dict(schema='voxshift-integrated-phase55-independent-source-review-v1',status='static_pass_no_concrete_blocker_runtime_controls_required',
        reviewer='/root/natural50_chronology',source_plan_sha256=sha(plan),review_recipe_sha256=sha(__file__),identities=identities,checks=checks,
        findings=[
            'Stored sourceHz and current common clamped P define the target playback frequency; both target builders now apply that same law to the Nyquist test. Source bandwidth and target band remain distinct.',
            'The full accepted positive coefficient array is scanned before inverse/narrowing in packed and ordinary paths. The maximum significant order is staged across both channels and committed with successful tables; the truncated64-bin observation bank is not used as a full-band certificate.',
            'The old reference is a value snapshot before mutation. A partially released audible generation remains an anchor; exactly fully released53 entries self-pair the new model and cannot revive stale crossfades.',
            'The strict54 reference/source-lattice/basis behavior remains literal. Only unrelatedBasis can attempt ordinary same-order correspondence. Every nonzero old contribution and the candidate contribute to a strict positive half-spacing-minus-maximum-order-times-step margin; missing metadata and ambiguous assignments remain unavailable.',
            'Instantaneous phase solve sign/root and antiphase stereo laws remain those of the unchanged shared solver. A source period changing slightly is not called the same physical frequency or a correct fundamental.',
            'The old280 observer fields remain exact strings. Appended32 birth/status fields are independent of the optional fixed110 witness, so natural accepted-birth coverage can be counted without silently dropping unsupported fixed-tone witnesses.'
        ],limits=[
            'This is source review only; no preprocessing, compiler, numeric witness, renderer, audio decode, browser/reference host or device action ran.',
            'Same-order uniqueness is not proof of note identity or F0. Wrong/independent-note controls, full natural output/body peaks and birth coverage remain required.',
            'Finite target coefficients are an accepted-engine precondition; policy valid(View) is not a sanitizer for arbitrary invalid arrays.',
            'The common current P clock premise holds, but target coefficient band changes retain existing retune cadence. Arbitrary samplewise automation alias exclusion is not established.',
            'Weak/missing C1 with source gcd1 may remain unavailable. No extra pitch-admission or70Hz/15kHz filter policy is integrated.',
            'Source literals do not establish macro0/observation equality after compiler optimization. Root must run complete output/common280 bridges, exact TRACE0/1, all controlled guards, full04/06 and later native/ARM/concurrent-load gates.'
        ],pure_observer_string_transform_evaluated=True,experiment_module_imported=False,compiler_or_DSP_executed=False,audio_or_device_access=False,
        production_or_author_source_modified=False,scratch_created=False,
        reviewer_setup_failure='First text audit omitted ast.AugAssign from allowed pure string/list construction; FIELDS += two literal names was rejected before transformer evaluation. Corrected reviewer only; author sources/controls unchanged.')
    OUT.mkdir();(OUT/'review.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(dict(receipt=str(OUT/'review.json'),sha256=sha(OUT/'review.json'))))

if __name__=='__main__':main()
