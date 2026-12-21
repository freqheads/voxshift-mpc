"""Prospective P080 correction: protocol readback tolerances, exact paired routes.

V1 plan/driver are retained unexecuted. This wrapper composes that numbered
driver without another host, processor, workspace or float-conversion model.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent080_preset_routes as recipe

ORIGINAL_PLAN = recipe.PLAN
ORIGINAL_SHA = 'e68e1123ac66aaf597aaad8df4220cd19e344636857a6828bcac6a6510fdb19b'
PLAN = recipe.EVIDENCE / 'agent080-prospective-plan-v2.json'
recipe.PLAN = PLAN


def state_checks(state, row):
    normalized_deltas = [actual - expected for actual, expected in
                         zip(state['normalized'][:8], row['normalized_eight'])]
    physical_deltas = [state['plain_state'][key] - expected for key, expected in
                       zip(recipe.IDS[:8], row['physical_eight'])]
    state['requested_control_readback_deltas'] = {
        'normalized_signed_eight': normalized_deltas,
        'physical_signed_eight': physical_deltas,
        'normalized_absolute_tolerance': 1e-6,
        'physical_absolute_tolerance': 1e-4}
    return {
        'eight_normalized_within_protocol_tolerance': all(abs(delta) <= 1e-6 for delta in normalized_deltas),
        'eight_physical_within_protocol_tolerance': all(abs(delta) <= 1e-4 for delta in physical_deltas),
        'selector_within_normalized_protocol_tolerance': abs(state['normalized'][10] - row['expected_selector']) <= 1e-6,
        'program_exact': state['program'] == row['expected_program'],
        'program_name_exact': state['program_name'] == recipe.NAMES[row['expected_program']],
        'extra_state_exact': state['extra_state_hex'] == bytes([1, row['expected_program']]).hex(),
        'metadata_exact': state['num_programs'] == 7 and state['num_parameters'] == 11
            and state['state_ids'] == recipe.IDS and state['unique_id'] == 0x467A6852 and state['channels'] == [2, 2],
    }


recipe.state_checks = state_checks


def prepare():
    if PLAN.exists() or (recipe.RUN / 'report.json').exists():
        raise FileExistsError('Never replace a plan or retry a capture')
    plan = recipe.core.read(recipe.core.checked_file({'path': str(ORIGINAL_PLAN), 'sha256': ORIGINAL_SHA}))
    for record in plan['source_records']:
        recipe.core.checked_file(record)
    recipe.core.checked_file(plan['input'])
    recipe.core._guard(plan, recipe.RUN, plan['planned_input_plus_outputs_and_metadata_bytes_upper'])
    plan['schema'] = 'voxshift-p100-native-preset-plan-v2'
    plan['created_utc'] = datetime.now(timezone.utc).isoformat()
    plan['prospective_correction'] = {
        'original_unexecuted_plan': recipe.core.record(ORIGINAL_PLAN),
        'original_driver_retained_unchanged': recipe.core.record(Path(recipe.__file__)),
        'reason': 'Before any plugin load or target-audio observation, root requested original protocol native requested-control tolerances instead of an extra predicted-plain exactness assertion that could depend on compiler multiply/add contraction.',
        'control_readback_tolerances': {'physical_absolute': 1e-4, 'normalized_absolute': 1e-6},
        'unchanged': 'All14 cases, prepared H125 bytes, original indices/names/IDs, lifecycle/reset, retention and exact paired observed normalized/plain-state/raw-audio comparisons.',
        'raw_values_and_deltas': 'Every before/after full state and signed requested-control physical/normalized delta vector retained in local case native-evidence.json. No predicted SDK float arithmetic is an acceptance criterion.',
        'plugin_host_loads_before_correction': 0, 'audio_outputs_before_correction': 0}
    plan['source_records'].append(recipe.core.record(Path(__file__)))
    plan['acceptance']['state'] = ('Pre and post all eight requested normalized readbacks within absolute1e-6, physical readbacks within absolute1e-4 (original protocol). Preset selector within normalized1e-6 and exact program/name/index; manual selector/program0. Each pair requires exact observed normalized eight, sonic/meter plain state and raw audio. Full chunk bytes and decoded states retained; only preset value and two-byte extra program identity may differ forindices1..6. No separate exact predicted-plain arithmetic assertion.')
    recipe.write_json(PLAN, plan)
    print(json.dumps({'plan': recipe.core.record(PLAN), 'driver': recipe.core.record(Path(__file__)),
                      'original_plan_retained': recipe.core.record(ORIGINAL_PLAN),
                      'plugin_host_loads': 0, 'planned_outputs': 14}, indent=2))


if __name__ == '__main__':
    if sys.argv[1:] == ['prepare']:
        prepare()
    elif len(sys.argv) == 4 and sys.argv[1] == 'execute':
        recipe.execute(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit('prepare | execute EXACT_PLAN_SHA ROOT_AUTHORIZATION_JSON')
