"""Frozen VoxShift candidate grid; shared transport/observers, no promotion."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np

from dsp_lab.cpp import get_include
from dsp_lab.metrics import harmonic_levels, rms
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

from rolling100_development import fixtures
from realtime_validation import (capture, check_capture_contract, digest, harmonic,
                                 queue_policy, resonances)

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / 'tests/fixtures/rolling100-candidate-grid-policy.json'
PROBE = ROOT / 'tests/rolling100_050_candidate_probe.cpp'
PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
HEADER = '1ef014b253a57a70aea909fbbb4cb44fb7e4b9c946358e100396bf61f7e7b269'
RATE = 48000


def pitch(audio, first, last, spec):
    """Retain the fixed independent shared observer; no expected-band input."""
    result = yin_f0(audio, RATE, start_frame=first, stop_frame=last, **spec)
    return {k: result[k] for k in ('voiced', 'reason', 'frequency_hz', 'confidence',
                                  'rms', 'candidates', 'analysis')}


def error_cents(observed, expected):
    return float(1200 * np.log2(observed / expected)) if observed else None


def immutable_package():
    package = toolchain()
    if package.get('source_commit') != PIN or package.get('editable_install'):
        raise ValueError('Require published noneditable efad DSP Lab pin')
    return package


def dependencies(policy_path=POLICY, *, explicit_profile=False):
    headers = sorted((ROOT/'plugins/VoxShift/src').glob('*.h'))
    if explicit_profile:
        # Detached innovation experiments are not in this engine's include
        # closure. Their independently owned live header must not invalidate a
        # frozen voiced-only candidate. Its frozen copy is still hash-bound.
        headers = [p for p in headers if p.name != 'InnovationFormantPolicy.h']
    imports = [ROOT/'comparison/parameter100_pitch_family.py'] if explicit_profile else []
    return [Path(__file__), PROBE, policy_path, *headers, *imports,
            *[ROOT/'comparison'/name for name in ('rolling100_development.py',
                'realtime_validation.py', 'parameter100_features.py')]]


def profile_probe(policy):
    """Apply only this study's declared phase/envelope setup differences.

    Historical prepare uses the original probe bytes. Explicit v2 profiles
    retain every other 050 setting and use source-controlled field spellings;
    JSON never injects C++. This is a VoxShift experiment policy, not transport.
    """
    baseline = json.loads(POLICY.read_text())['profile']
    profile = policy.get('profile')
    allowed = {
        'stabilizeTargetPhase': (True, False),
        'scaleSourcePhaseResiduals': (True, False),
        'envelopeProfile': ('r4SignificantLines', 'vocal180Hz2F0'),
    }
    if not isinstance(profile, dict) or set(profile) != set(baseline):
        raise ValueError('Explicit grid profiles retain all 050 setup fields')
    for field, value in profile.items():
        if field in allowed:
            if type(value) is not type(baseline[field]) or value not in allowed[field]:
                raise ValueError('Invalid explicit phase/envelope profile')
        elif type(value) is not type(baseline[field]) or value != baseline[field]:
            raise ValueError('Explicit grid changes only phase/envelope setup')
    source = PROBE.read_text()
    for field in allowed:
        previous = baseline[field]
        current = profile[field]
        def literal(value):
            return ('true' if value else 'false') if type(value) is bool else 'vox::CycleEnvelopeProfile::'+value
        anchor = 'settings.'+field+'='+literal(previous)+';'
        if source.count(anchor) != 1:
            raise ValueError('Frozen 050 setup anchor changed')
        source = source.replace(anchor, 'settings.'+field+'='+literal(current)+';')
    return source


def prepare(folder, policy_path=None):
    package = immutable_package()
    explicit = policy_path is not None
    policy_path = POLICY if policy_path is None else policy_path.resolve()
    policy = json.loads(policy_path.read_text())
    if explicit and (not isinstance(policy, dict) or policy.get('schema') != 'voxshift-rolling100-candidate-grid-policy-v2'):
        raise ValueError('Explicit profiles require a versioned v2 policy')
    expected_header = policy.get('engine_source_sha256') if explicit else HEADER
    if sha256(ROOT/'plugins/VoxShift/src/LowLatencyVoiceEngine.h') != expected_header:
        raise ValueError('Expected released046 source; use a new policy for another engine')
    probe_source = profile_probe(policy) if explicit else None
    data = fixtures()
    folder.mkdir(parents=True, exist_ok=False)
    shutil.copytree(ROOT/'plugins/VoxShift/src', folder/'source')
    shutil.copy2(PROBE, folder/PROBE.name)
    if explicit:
        (folder/PROBE.name).write_text(probe_source)
    calibration = {}
    for name, item in data.items():
        calibration[name] = []
        for first, last in policy['analysis_windows_frames']:
            expected = float(np.mean(item['frequency_hz'][first:last]))
            raw = pitch(item['audio'], first, last, policy['yin'])
            phase = np.cumsum(item['frequency_hz']) / RATE
            ideals = {}
            for p in (-12, 0, 12):
                P = 2**(p/12)
                signal = (.2*np.sin(2*np.pi*P*phase)).astype(np.float32)
                ideal = pitch(signal, first, last, policy['yin'])
                ideal['error_cents'] = error_cents(ideal['frequency_hz'], expected*P)
                ideals[str(p)] = ideal
            raw['error_cents'] = error_cents(raw['frequency_hz'], expected)
            calibration[name].append({'support_frames':[first,last], 'truth_mean_hz':expected,
                                      'raw':raw, 'ideal_sine_targets':ideals})
    formants = {}
    for name in policy['formant_sources']:
        f0 = float(data[name]['frequency_hz'][0])
        for p, f in policy['grid']:
            ideal, gain = harmonic(f0*2**(p/12), f, len(data[name]['audio']))
            peaks = resonances(ideal, f0*2**(p/12), *policy['formant_window_frames'])
            targets = np.asarray([800.,1600.,3200.])*2**(f/12)
            errors = [float(12*np.log2(c/t)) for c,t in zip(peaks['centers_hz'],targets)]
            indices = [i for i,v in enumerate(errors) if abs(v)<=1.]
            formants[f'{name}:{p},{f}'] = {'ideal_audio_sha256':digest(ideal), 'fixed_input_gain':gain,
                'ideal_centers_hz':peaks['centers_hz'], 'true_centers_hz':targets.tolist(),
                'errors_st':errors, 'identifiable_indices':indices,
                'qualified':len(errors)==3 and len(indices)>=2}
    frozen = {'schema':'voxshift-rolling100-candidate-grid-freeze-v1', 'policy':policy,
        'package':package, 'dependencies':{str(p.relative_to(ROOT)):sha256(p) for p in dependencies(policy_path, explicit_profile=explicit)},
        'frozen_headers':{p.name:sha256(p) for p in (folder/'source').glob('*.h')},
        'fixtures':{name:{'sha256':digest(v['audio']), 'frames':len(v['audio']),
            'fixed_input_gain':v['fixed_input_gain']} for name,v in data.items()},
        'pitch_calibration':calibration, 'ideal_formant_calibration':formants,
        'git_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()}
    if explicit:
        frozen['schema'] = 'voxshift-rolling100-candidate-grid-freeze-v2'
        frozen['explicit_policy_path'] = str(policy_path.relative_to(ROOT))
        frozen['frozen_probe_sha256'] = sha256(folder/PROBE.name)
        frozen['probe_setup_source'] = probe_source[probe_source.index('    vox::RealtimeSettings settings;'):probe_source.index('    engine.reset(controls);')]
        for source in dependencies(policy_path, explicit_profile=True):
            destination = folder/'frozen-files'/source.relative_to(ROOT)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
    write_json(folder/'freeze.json',frozen)
    print(folder/'freeze.json',flush=True)


def verify(freeze, path):
    explicit = freeze.get('schema') == 'voxshift-rolling100-candidate-grid-freeze-v2'
    policy_path = ROOT/freeze['explicit_policy_path'] if explicit else POLICY
    if freeze['dependencies'] != {str(p.relative_to(ROOT)):sha256(p) for p in dependencies(policy_path, explicit_profile=explicit)}:
        raise ValueError('Live dependency changed since prospective freeze')
    if freeze['frozen_headers'] != {p.name:sha256(p) for p in (path/'source').glob('*.h')}:
        raise ValueError('Frozen header changed')
    if explicit:
        if freeze['frozen_probe_sha256'] != sha256(path/PROBE.name):
            raise ValueError('Frozen explicit profile probe changed')
        for relative, expected in freeze['dependencies'].items():
            if sha256(path/'frozen-files'/relative) != expected:
                raise ValueError('Frozen experiment adapter dependency changed')


def run(freeze_path, output):
    immutable_package()
    freeze=json.loads(freeze_path.read_text()); policy=freeze['policy']; parent=freeze_path.parent
    verify(freeze,parent)
    data=fixtures()
    if {name:digest(v['audio']) for name,v in data.items()} != {name:v['sha256'] for name,v in freeze['fixtures'].items()}:
        raise ValueError('Fixture bytes changed')
    output.mkdir(parents=True,exist_ok=False)
    include=get_include(); compiler=os.environ.get('CXX','c++')
    flags=['-std=c++17','-O2','-fvisibility=hidden','-fvisibility-inlines-hidden',
           '-ffunction-sections','-fdata-sections']
    if sys.platform=='darwin':
        sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
        flags+=['-isystem',str(sdk/'usr/include/c++/v1')]
    binary=output/'probe'; command=[compiler,*flags,'-I'+str(parent/'source'),'-I'+str(include),str(parent/PROBE.name),'-o',str(binary)]
    b=subprocess.run(command,capture_output=True,text=True,timeout=90)
    (output/'compile.log').write_text(b.stdout+b.stderr)
    if b.returncode:raise RuntimeError(b.stderr)
    verify(freeze,parent)
    contract={**queue_policy(0),'thresholds':{'wet_reconstruction_max_absolute_error':4*float(np.finfo(np.float32).eps),'output_stem_max_absolute_error':0.}}
    report={'schema':'voxshift-rolling100-candidate-grid-report-v1','status':'running',
        'freeze_sha256':sha256(freeze_path),'build':{'argv':command,'binary_sha256':sha256(binary),
          'compiler':subprocess.check_output([compiler,'--version'],text=True),'package':toolchain()},
        'cases':[], 'audio_retained':False, 'scope':policy['scope']}
    write_json(output/'summary.json',report)
    with audio_workspace() as work:
        for name,item in data.items():
            for p,f in policy['grid']:
                verify(freeze,parent)
                tag=f'{name}-p{p:+d}f{f:+d}'
                audio,stems,rows,meta=capture(binary,Path(work),output/'observations',tag,item['audio'],p,f)
                check_capture_contract(meta,contract)
                runtime={key:meta['maximum_observations'][key]==0 for key in ('modelFailures','futureReadAttempts','staleReadAttempts','filterFailures')}
                row={'id':tag,'source':name,'pitch_st':p,'formant_st':f,'metadata':meta,
                     'runtime_checks':runtime,'runtime_pass':all(runtime.values()),
                     'raw_peak':float(np.max(np.abs(audio))), 'tail_peak':float(np.max(np.abs(audio[48000:]))),
                     'leading_silence_peak':float(np.max(np.abs(audio[:4800]))),
                     'neutral_exact':bool(np.array_equal(audio,item['audio'])) if p==f==0 else None,
                     'pitch_windows':[]}
                for i,(first,last) in enumerate(policy['analysis_windows_frames']):
                    observed=pitch(audio,first,last,policy['yin'])
                    cal=freeze['pitch_calibration'][name][i]; ideal=cal['ideal_sine_targets'][str(p)]
                    expected=cal['truth_mean_hz']*2**(p/12)
                    qualified=cal['raw']['voiced'] and abs(cal['raw']['error_cents'])<=25 and ideal['voiced'] and abs(ideal['error_cents'])<=25
                    error=error_cents(observed['frequency_hz'],expected)
                    row['pitch_windows'].append({'observed':observed,'truth_mean_hz':expected,
                        'error_cents':error,'source_and_ideal_observer_qualified':qualified,
                        'pitch_gate':(observed['voiced'] and error is not None and abs(error)<=25) if qualified else None})
                if name in policy['formant_sources']:
                    first,last=policy['formant_window_frames']
                    observed=pitch(audio,first,last,policy['yin'])
                    peaks=resonances(audio,observed['frequency_hz'],first,last)
                    cal=freeze['ideal_formant_calibration'][f'{name}:{p},{f}']
                    errors=[float(12*np.log2(c/t)) for c,t in zip(peaks['centers_hz'],cal['true_centers_hz'])]
                    row['formants']={'observation':peaks,'errors_st':errors,'calibration_key':f'{name}:{p},{f}',
                        'source_calibrated_indices':cal['identifiable_indices'],
                        'gate':(len(errors)==3 and all(abs(errors[i])<=1 for i in cal['identifiable_indices'])) if cal['qualified'] else None}
                    if p==12:
                        source_f0=float(item['frequency_hz'][0])
                        levels=harmonic_levels(stems[:,4:6],source_f0,RATE,start_frame=first,stop_frame=last,max_harmonics=72)
                        odd_power=sum(10**(v/10)/2 for v in levels[::2]); power=float(rms(stems[first:last,4:6]))**2
                        leak=float(10*np.log10(max(odd_power,1e-30)/max(power,1e-30)))
                        row['octave_up_source_odd_leakage']={'db_relative_wet_rms':leak,'gate':leak<=-30.}
                report['cases'].append(row)
                write_json(output/'summary.json',report)
                print(tag,flush=True)
    verify(freeze,parent)
    report['runtime_all_pass']=all(c['runtime_pass'] for c in report['cases'])
    report['neutral_all_exact']=all(c['neutral_exact'] is not False for c in report['cases'])
    windows=[w for c in report['cases'] for w in c['pitch_windows']]
    report['pitch_counts']={k:sum(w['pitch_gate'] is v for w in windows) for k,v in [('pass',True),('fail',False),('inconclusive',None)]}
    report['formant_counts']={k:sum(c.get('formants',{}).get('gate') is v for c in report['cases'] if 'formants' in c) for k,v in [('pass',True),('fail',False),('inconclusive',None)]}
    report['leakage_counts']={k:sum(c['octave_up_source_odd_leakage']['gate'] is v for c in report['cases'] if 'octave_up_source_odd_leakage' in c) for k,v in [('pass',True),('fail',False)]}
    report['status']='complete_diagnostic_not_production_qualified'
    write_json(output/'summary.json',report)
    print(json.dumps({k:report[k] for k in ('status','runtime_all_pass','neutral_all_exact','pitch_counts','formant_counts','leakage_counts')},indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__); subs=parser.add_subparsers(dest='command',required=True)
    p=subs.add_parser('prepare'); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--policy', type=Path, help='Explicit prospectively versioned phase/envelope profile; omitted preserves original050 policy')
    r=subs.add_parser('run');r.add_argument('--freeze',type=Path,required=True);r.add_argument('--output',type=Path,required=True)
    a=parser.parse_args()
    if a.command=='prepare':prepare(a.output.resolve(), a.policy)
    else:run(a.freeze.resolve(),a.output.resolve())


if __name__=='__main__':main()
