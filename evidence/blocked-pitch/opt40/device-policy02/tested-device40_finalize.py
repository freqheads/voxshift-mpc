"""Record the reviewed wrapper-only Opt40 finalization; no builds or network."""
from pathlib import Path
import importlib.util
import json
import shutil

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = Path('/private/tmp/voxshift-opt40-device40/prepared01')
OUT = HERE.parents[2] / 'evidence/blocked-pitch/opt40/device-screen01'


def main():
    spec = importlib.util.spec_from_file_location('device40_final_source_policy', HERE / 'device40.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    prep = json.loads((ROOT / 'pilot-prepare36.json').read_text())
    module.require(prep['ready'] is True and prep['all_build_origins_unchanged'] is True and
                   prep['owned_build_workspace_removed'] is True and 'wrapper_policy_finalization' not in prep,
                   'One explicit policy-only finalization requires completed clean builds')
    wrapper = (HERE / 'device40.py').resolve()
    old = prep['wrapper']
    module.require(old['path'] == str(wrapper) and sha256(OUT / 'device40.py') == old['sha256'],
                   'Retained prior wrapper snapshot must match compiled preparation origin')
    for item in prep['frozen_inputs']:
        if Path(item['path']).resolve() != wrapper:
            module.checked(item)
    for item in [*prep['libraries'].values(), prep['probe_build']['binary'], prep['probe_build']['dependency']]:
        module.checked(item)
    history = OUT / 'history'
    history.mkdir(exist_ok=True)
    prior = history / 'device40-before-final-promotion.py'
    module.require(not prior.exists(), 'Prior finalization evidence already exists')
    shutil.copyfile(OUT / 'device40.py', prior)
    current = module.ident(wrapper)
    prep['wrapper'] = current
    prep['frozen_inputs'] = [current if Path(item['path']).resolve() == wrapper else item
                             for item in prep['frozen_inputs']]
    prep['frozen_inputs'].append(module.ident(__file__))
    prep['wrapper_policy_finalization'] = dict(old=old, current=current, retained_prior=module.ident(prior),
        recipe=module.ident(__file__), compiled_consumer_headers_flags_probe_libraries_unchanged=True,
        reason='Independent policy review required final publication inside the monotonic bound and late-result invalidation; no compiled DSP/probe source, header, flag or artifact changed.')
    shutil.copyfile(wrapper, OUT / 'device40.py')
    shutil.copyfile(__file__, OUT / 'device40_finalize.py')
    for path in [ROOT / 'pilot-prepare36.json', OUT / 'pilot-prepare36.json', OUT / 'preparation.json']:
        write_json(path, prep)
    print(json.dumps(dict(finalized=True, wrapper=current, compiled_artifacts_unchanged=True,
                          network_action=False, builds_started=False)))


if __name__ == '__main__':
    main()
