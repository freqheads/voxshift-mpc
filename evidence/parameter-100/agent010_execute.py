#!/usr/bin/env python3
"""Execute only root-approved C010 smoke pairs through existing own-host audit."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'comparison'))
from parameter100_pulse_observer import make_observer_callback
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import write_json
import numpy as np

PARENT = ROOT/'evidence/parameter-100/agent016-execute.py'
spec = importlib.util.spec_from_file_location('c010_existing_audit', PARENT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
audit.PLAN = ROOT/'evidence/parameter-100/agent010-prospective-plan.json'
audit.PLAN_SHA = 'dd791262edc95dc81ad12094b1bfd5a5848a7d9db8d785a17b10c89bd985004f'
audit.AUTHORIZATION = ('Root approved exact C010 plan SHA256 '+audit.PLAN_SHA+
    ' initial smoke indices [19,23,22] ONLY; once each exportoff/query, six retained outputs; '
    'no remaining42 without root continuation. No reference/natural/heldout access.')
audit.__file__ = str(Path(__file__).resolve())
audit.make_observer_callback = make_observer_callback
_original_invariants = audit.invariant_checks


def invariants(c, row, frames):
    result = _original_invariants(c, row, frames)
    result['global']['source_excursion_bound'] = c['maximumReadExcursion'] <= 2*48000/65+1+1.e-7
    for ch, values in enumerate(result['per_channel']):
        values.pop('qualified_weight_bound')
        values['qualified_and_fallback_account_for_all_samples'] = (
            c['qualifiedSamples'][ch]+c['fallbackSamples'][ch]+c['safetyZeroSamples'][ch] == frames)
        values['zero_support_is_permitted_without_STFT'] = c['minimumQualifiedWeight'][ch] >= 0
        values['zero_pulse_engine_failures'] = all(c[key][ch] == 0 for key in (
            'safetyZeroSamples','missingEpochBirths','supportBoundFailures','divisionGuards','lowWeightSamples'))
        values['fixed_gain_bound'] = .25-1.e-7 <= c['minimumPulseGain'][ch] <= c['maximumPulseGain'][ch] <= 4+1.e-7
    result['qualification'] = 'C010 pulse-zero samples qualified; no positive weight floor; all safety errors visible'
    return result


audit.invariant_checks = invariants


def summarize(plan):
    audit.verify_sources(plan, runtime=True)
    run = Path(plan['proposed_run_directory'])
    auth = json.loads((run/'authorization.json').read_text())
    audit.checked(auth['execution_driver'])
    rows = []
    for index in (19,23,22):
        case = plan['cases'][index]
        directory = run/f'{index:03d}-{case["id"]}'
        result = json.loads((directory/'pair-result.json').read_text())
        features = json.loads(audit.checked(result['features']).read_text())
        signal = read_float32_stereo(directory/'query.wav',48000)
        rows.append({'index':index,'case':case,'result':audit.record(directory/'pair-result.json'),
                     'audio_pair_byte_equal':result['export_query_audio_byte_equal'],
                     'raw_counters':result['raw_counters'],'engineering_invariants':result['engineering_invariants'],
                     'features':features,'silent_preroll_first12000_peak':float(np.max(np.abs(signal[:12000]))),
                     'last4800_frames_peak':float(np.max(np.abs(signal[-4800:])))})
    report={'schema':'voxshift-agent010-c010-approved-smoke-v1','status':'three_smoke_pairs_complete',
            'plan':audit.record(audit.PLAN),'authorization':auth,'execution_driver':audit.record(__file__),
            'parent_driver':audit.record(PARENT),'completed_pairs':3,'retained_outputs':6,
            'unrun_declared_pairs':42,'rows':rows,'storage_after':audit.guard(plan),
            'all_audio_pairs_byte_equal':all(row['audio_pair_byte_equal'] for row in rows),
            'reference_accesses':0,'natural_or_heldout_accesses':0,
            'scope':'Own-source actual engineering observations; raw levels/families; no soundidentity or perceptualpass'}
    target=ROOT/'evidence/parameter-100/agent010-smoke-report.json'
    if target.exists(): raise FileExistsError(target)
    write_json(target,report)
    print(json.dumps({'report':audit.record(target),'retained_outputs':6,
                      'all_byte_equal':report['all_audio_pairs_byte_equal']}),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--initialize',action='store_true')
    group.add_argument('--pair',type=int,choices=(19,23,22))
    group.add_argument('--summarize',action='store_true')
    args=parser.parse_args()
    plan=audit.load_plan()
    if args.initialize: audit.initialize(plan)
    elif args.pair is not None: audit.pair(plan,args.pair)
    else: summarize(plan)


if __name__=='__main__': main()
