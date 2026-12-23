"""Fixed063 natural-envelope profile using the unchanged050 grid measurements.

Only this new entry point selects c970 and the063 setup. The original050/056
adapter defaults, policies and results remain unchanged. This adapter owns the
plugin profile; shared DSP Lab still owns transport, metrics and provenance.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import realtime_native
import rolling100_candidate_grid as grid

ROOT=Path(__file__).resolve().parents[1]
PIN='c9708385e89e8054c9dfe0c6010d3214826f5036'
POLICY=ROOT/'tests/fixtures/rolling100-natural-grid-policy.json'

def select_profile():
    grid.PIN=PIN
    original_dependencies=grid.dependencies
    def dependencies(policy_path=grid.POLICY, *, explicit_profile=False):
        return original_dependencies(policy_path,explicit_profile=explicit_profile)+[
            Path(__file__),Path(realtime_native.__file__),
            ROOT/'comparison/parameter100_native.py',ROOT/'comparison/pitch_guard_vocals.py']
    grid.dependencies=dependencies
    def probe(policy):
        profile=policy['profile']
        declared=json.loads(POLICY.read_text())['profile']
        if profile!=declared or profile!=realtime_native.validate_settings(profile):
            raise ValueError('This entry point only builds its frozen063 profile')
        text=grid.PROBE.read_text()
        first=text.index('    vox::RealtimeSettings settings;')
        last=text.index('    engine.reset(controls);')
        setup=realtime_native.prepare_sequence(profile)
        old='engine_.prepare(float(sr),realtimeSettings);setLatency(engine_.latencySamples());'
        if setup.count(old)!=1:raise ValueError('Native setup anchor changed')
        setup=setup.replace(old,'engine.prepare(float(rate),realtimeSettings);').replace('realtimeSettings','settings')
        return text[:first]+'    '+setup+'\n'+text[last:]
    grid.profile_probe=probe

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True)
    a=s.add_parser('prepare');a.add_argument('--output',type=Path,required=True)
    a=s.add_parser('run');a.add_argument('--freeze',type=Path,required=True);a.add_argument('--output',type=Path,required=True)
    a=p.parse_args();select_profile()
    if a.command=='prepare':grid.prepare(a.output.resolve(),POLICY)
    else:grid.run(a.freeze.resolve(),a.output.resolve())

if __name__=='__main__':main()
