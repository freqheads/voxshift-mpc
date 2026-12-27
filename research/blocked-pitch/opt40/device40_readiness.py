"""Derive the root-authorized one-predicate coordination admission artifact.

This local-only recipe preserves the original controller and all compiled DSP.
It creates no release, SSH operation, probe execution or timing observation.
"""
from pathlib import Path
import difflib
import importlib.util
import json
import shutil

from dsp_lab.provenance import write_json

HERE = Path(__file__).resolve().parent
ROOT = Path('/private/tmp/voxshift-opt40-device40/prepared01')
OUT = HERE.parents[2] / 'evidence/blocked-pitch/opt40/device-screen01'


def main():
    spec = importlib.util.spec_from_file_location('device40_readiness_policy_source', HERE / 'device40.py')
    policy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(policy)
    prep = policy.read(ROOT / 'pilot-prepare36.json')
    policy.require(prep['ready'] is True and prep['all_build_origins_unchanged'] is True and
                   'root_readiness_amendment' not in prep and not (ROOT / 'pilot-started36.json').exists(),
                   'Fresh root coordination amendment before any device execution required')
    wrapper = (HERE / 'device40.py').resolve()
    old_wrapper = prep['wrapper']
    for item in prep['frozen_inputs']:
        if Path(item['path']).resolve() != wrapper:
            policy.checked(item)
    for item in [*prep['libraries'].values(), prep['probe_build']['binary'], prep['probe_build']['dependency']]:
        policy.checked(item)
    policy.require(policy.ident(OUT / 'device40.py')['sha256'] == old_wrapper['sha256'],
                   'Prior wrapper snapshot must match the current preparation')
    original = policy.checked(prep['controller']).read_text()
    policy.require(original.count(policy.ORIGINAL_PREDICATE) == 1, 'Exactly one original admission predicate required')
    derived = original.replace(policy.ORIGINAL_PREDICATE, policy.READINESS_PREDICATE, 1)
    artifact = ROOT / 'controller40-root-readiness.py'
    with artifact.open('x') as stream:
        stream.write(derived)
    copied = OUT / 'controller40-root-readiness.py'
    shutil.copyfile(artifact, copied)
    diff = OUT / 'controller40-readiness.diff'
    diff.write_text(''.join(difflib.unified_diff(original.splitlines(keepends=True), derived.splitlines(keepends=True),
        fromfile='immutable-original-device36.py', tofile='owned-controller40-root-readiness.py')))
    proof = dict(schema='voxshift-opt40-controller-one-predicate-derivation-v1',
        original=prep['controller'], derived=policy.ident(artifact), replacement_count=1,
        old_predicate=policy.ORIGINAL_PREDICATE, new_predicate=policy.READINESS_PREDICATE,
        diff=policy.ident(diff), recipe=policy.ident(__file__),
        unchanged='All host, scope, source, time, transport, process, guard, output, FP, callback, cleanup and failure bytes unchanged.',
        authority='Root explicitly accepted two actual fresh ACKs plus bound UI idle/empty-turn metadata for this standalone non-app-mutating synthetic screen. No UI ACK is claimed.')
    write_json(OUT / 'controller40-readiness-derivation.json', proof)
    prior = OUT / 'history/device40-before-root-readiness.py'
    policy.require(not prior.exists(), 'Prior readiness amendment evidence already exists')
    shutil.copyfile(OUT / 'device40.py', prior)
    current = policy.ident(wrapper)
    prep['wrapper'] = current
    prep['root_readiness_controller'] = proof['derived']
    prep['root_readiness_derivation'] = policy.ident(OUT / 'controller40-readiness-derivation.json')
    prep['frozen_inputs'] = [current if Path(item['path']).resolve() == wrapper else item for item in prep['frozen_inputs']]
    prep['frozen_inputs'] += [policy.ident(__file__), proof['derived'], prep['root_readiness_derivation'], policy.ident(diff)]
    prep['root_readiness_amendment'] = dict(prior_wrapper=old_wrapper, current_wrapper=current,
        retained_prior_wrapper=policy.ident(prior), recipe=policy.ident(__file__),
        strict_three_actual_ACKs_uses_original_controller=True,
        two_actual_ACKs_and_UI_idle_uses_only_derived_controller=True,
        compiled_artifacts_unchanged=True, owners_fresh_ACK_complete_not_fabricated=True,
        device_execution_or_release_created=False)
    policy.validate_controller_derivation(prep)
    shutil.copyfile(wrapper, OUT / 'device40.py')
    shutil.copyfile(__file__, OUT / 'device40_readiness.py')
    for path in [ROOT / 'pilot-prepare36.json', OUT / 'pilot-prepare36.json', OUT / 'preparation.json']:
        write_json(path, prep)
    print(json.dumps(dict(amended=True, original_controller=prep['controller'], derived_controller=proof['derived'],
        wrapper=current, compiled_artifacts_unchanged=True, device_execution=False, release_created=False)))


if __name__ == '__main__':
    main()
