"""Frozen VoxShift innovation-formant comparisons, not an engine promotion.

DSP Lab supplies shared kernels, signals, process transport and provenance.
This thin adapter owns VoxShift's unchanged fixture, rational target transfer,
peak-selection policy and gates. SciPy supplies the numerical primitives.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, localcontext
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

import numpy as np
from scipy import signal, ndimage
from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import normal_noise, time_axis, tone

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / 'plugins/VoxShift/src/InnovationFormantPolicy.h'
PROBE = ROOT / 'tests/innovation_formant_policy_probe.cpp'
POLICY = ROOT / 'tests/fixtures/innovation-u2-policy.json'
U3_POLICY = ROOT / 'tests/fixtures/innovation-u3-policy.json'
U1_POLICY = ROOT / 'tests/fixtures/innovation-u1-policy.json'
U1_REFERENCE = ROOT / 'evidence/rolling100/innovation-u1-reference.json'
U2_REFERENCE = ROOT / 'evidence/rolling100/innovation-u2.json'
U3_ID = 'u3-w512-d0-r9995'
U4_ID = 'u4-burg-w512-d0-r9995'
U4_POLICY = ROOT / 'tests/fixtures/innovation-u4-policy.json'
U5_ID = 'u5-burg-raw-activity'
U5_POLICY = ROOT / 'tests/fixtures/innovation-u5-policy.json'
U6_POLICY = ROOT / 'tests/fixtures/innovation-u6-policy.json'
U6_IDS = ['u6-burg-bw0', 'u6-burg-bw50', 'u6-burg-bw100', 'u6-burg-bw200']
U7_POLICY = ROOT / 'tests/fixtures/innovation-u7-policy.json'
U7_IDS = ['u7-burg-order6', 'u7-burg-order8', 'u7-burg-order10', 'u7-burg-order12']
U6_REFERENCE = ROOT / 'evidence/rolling100/innovation-u6.json'
U5_REFERENCE = ROOT / 'evidence/rolling100/innovation-u5.json'
CONDITIONING_PIN = 'd533560456ee45ed2e0fec42f0d69d6f63b47753'
U4_REFERENCE = ROOT / 'evidence/rolling100/innovation-u4.json'
U3_REFERENCE = ROOT / 'evidence/rolling100/innovation-u3.json'
BURG_PIN = '08e6f0a53e0aeff956e5cfc98a2dee27fa943d75'
PIN = 'e6f2cd33f65ef3605825783325dd7b4bb6aed670'
RATE = 48000

def digest_array(a):return hashlib.sha256(np.asarray(a,dtype='<f4').tobytes()).hexdigest()

def polynomial_multiply(a,b):
    result=[Decimal(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):result[i+j]+=x*y
    return result

def polynomial_power(a,n):
    result=[Decimal(1)]
    for _ in range(n):result=polynomial_multiply(result,a)
    return result

def oracle(source,a,ratio):
    """Independent 50-digit rational transfer recurrence, zero initial state.

    H=A(q)*(1-lambda*q)^p / sum a[k]*(q-lambda)^k*(1-lambda*q)^(p-k).
    Uses actual double coefficients/lambda as inputs; no shared filter code.
    """
    if ratio==1:return np.asarray(source,dtype=np.float64)
    with localcontext() as context:
        context.prec=50
        aa=[Decimal.from_float(float(x)) for x in a]
        lam=Decimal.from_float((1.-ratio)/(1.+ratio));order=len(a)-1
        numerator=polynomial_multiply(aa,polynomial_power([Decimal(1),-lam],order))
        denominator=[Decimal(0)]*(order+1)
        for k,ak in enumerate(aa):
            term=polynomial_multiply(polynomial_power([-lam,Decimal(1)],k),polynomial_power([Decimal(1),-lam],order-k))
            for j,value in enumerate(term):denominator[j]+=ak*value
        x=[Decimal.from_float(float(v)) for v in source]
        y=[]
        for i in range(len(x)):
            value=sum((b*x[i-k] for k,b in enumerate(numerator) if k<=i),Decimal(0))
            value-=sum((denominator[k]*y[i-k] for k in range(1,min(i,len(denominator)-1)+1)),Decimal(0))
            y.append(value/denominator[0])
        return np.array([float(v) for v in y])

def centers(f,db,targets):
    smooth=ndimage.gaussian_filter1d(np.asarray(db),50./(f[1]-f[0]),mode='nearest')
    peaks,properties=signal.find_peaks(smooth,prominence=1.)
    answer=[]
    for target in targets:
        permitted=[j for j,p in enumerate(peaks) if abs(12*np.log2(f[p]/target))<=5]
        if not permitted:answer.append(None);continue
        j=max(permitted,key=lambda k:properties['prominences'][k]);p=peaks[j]
        answer.append({'hz':float(f[p]),'db':float(smooth[p]),'prominence_db':float(properties['prominences'][j])})
    return answer

def spectrum(audio,targets):
    f,power=signal.welch(audio[24000:96000],fs=RATE,nperseg=16384)
    return centers(f,10*np.log10(np.maximum(power,1e-30)),targets)


def sources(policy_path=POLICY):
    paths = [HEADER, PROBE, Path(__file__), policy_path, U1_POLICY, U1_REFERENCE]
    if policy_path != POLICY:
        paths.extend([POLICY, U2_REFERENCE])
    if policy_path in [U4_POLICY, U5_POLICY, U6_POLICY, U7_POLICY]:
        paths.extend([U3_POLICY, U3_REFERENCE])
    if policy_path in [U5_POLICY, U6_POLICY, U7_POLICY]:
        paths.extend([U4_POLICY, U4_REFERENCE])
    if policy_path in [U6_POLICY, U7_POLICY]:
        paths.extend([U5_POLICY, U5_REFERENCE])
    if policy_path == U7_POLICY:
        paths.extend([U6_POLICY, U6_REFERENCE])
    return {str(p.relative_to(ROOT)): sha256(p) for p in paths}


def validate_policy(policy):
    """Permit historical studies or each single prospectively declared design."""
    if policy['schema'] == 'voxshift-innovation-u7-policy-v1':
        previous = json.loads(U6_POLICY.read_text())
        validate_policy(previous)
        unchanged = set(previous) - {'schema', 'status', 'profiles', 'historical', 'promotion'}
        if any(policy.get(key) != previous[key] for key in unchanged):
            raise ValueError('U7 preserves all U6 common fixtures, runtime and acceptance policies')
        u5 = json.loads(U5_POLICY.read_text())['profiles'][-1]
        profiles = [{**u5, 'id': name, 'order': order,
                     'role': 'prospectively declared U7 lower-order candidate'}
                    for name, order in zip(U7_IDS, [6, 8, 10, 12])]
        if policy['profiles'] != [*previous['profiles'], *profiles]:
            raise ValueError('Only fixed U7 order6/8/10/12 changes from U5 are permitted')
        if policy['historical'] != {**previous['historical'],
                                    'u6_reference': str(U6_REFERENCE.relative_to(ROOT)),
                                    'u6_reference_sha256': sha256(U6_REFERENCE)}:
            raise ValueError('Historical U6 identity changed')
        design = policy['order_experiment']
        if (design['orders'] != [6, 8, 10, 12]
                or design['reference_order'] != 24
                or design['reference_profile'] != U5_ID
                or design['candidate_bandwidth_conditioning_macro'] != 0
                or design['added_bandwidth_hz'] != 0):
            raise ValueError('U7 order-only declaration changed')
        return U7_IDS
    if policy['schema'] == 'voxshift-innovation-u6-policy-v1':
        previous = json.loads(U5_POLICY.read_text())
        validate_policy(previous)
        unchanged = set(previous) - {'schema', 'status', 'pin', 'profiles', 'historical', 'promotion'}
        if any(policy.get(key) != previous[key] for key in unchanged):
            raise ValueError('U6 must preserve all U5 common, fixture and acceptance policies')
        profiles = [{**previous['profiles'][-1], 'id': name,
                     'role': 'explicit zero-bandwidth U6 identity control' if hz == 0
                             else 'prospectively declared U6 bandwidth candidate',
                     'added_bandwidth_hz': hz}
                    for name, hz in zip(U6_IDS, [0, 50, 100, 200])]
        if policy['profiles'] != [*previous['profiles'], *profiles] or policy['pin'] != CONDITIONING_PIN:
            raise ValueError('Only the fixed0/50/100/200 Hz U6 profiles are permitted')
        if policy['historical'] != {**previous['historical'],
                                    'u5_reference': str(U5_REFERENCE.relative_to(ROOT)),
                                    'u5_reference_sha256': sha256(U5_REFERENCE)}:
            raise ValueError('Historical U5 identity changed')
        design = policy['bandwidth_conditioning']
        if (design['macro'] != 'VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING'
                or design['default_macro'] != 0 or design['candidate_macro'] != 1
                or design['runtime_pin'] != CONDITIONING_PIN
                or design['identity_control_hz'] != 0
                or design['added_bandwidth_candidates_hz'] != [50, 100, 200]):
            raise ValueError('U6 bandwidth conditioning declaration changed')
        return U6_IDS[1:]
    if policy['schema'] == 'voxshift-innovation-u5-policy-v1':
        previous = json.loads(U4_POLICY.read_text())
        validate_policy(previous)
        unchanged = set(previous) - {'schema', 'status', 'profiles', 'historical', 'promotion'}
        if any(policy.get(key) != previous[key] for key in unchanged):
            raise ValueError('U5 must preserve all U4 analyzer, fixture and acceptance policies')
        expected = {**previous['profiles'][-1], 'id': U5_ID,
                    'role': 'only prospectively declared U5 candidate', 'raw_activity_gate': True}
        if policy['profiles'] != [*previous['profiles'], expected]:
            raise ValueError('Only the single raw-support U5 candidate is permitted')
        if policy['historical'] != {**previous['historical'],
                                    'u4_reference': str(U4_REFERENCE.relative_to(ROOT)),
                                    'u4_reference_sha256': sha256(U4_REFERENCE)}:
            raise ValueError('Historical U4 identity changed')
        gate = policy['raw_activity_eligibility']
        if (gate['macro'] != 'VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE'
                or gate['default_macro'] != 0 or gate['candidate_macro'] != 1
                or gate['minimum_mean_square'] != previous['common_model']['minimum_windowed_energy']):
            raise ValueError('U5 raw-support gate declaration changed')
        return [U5_ID]
    if policy['schema'] == 'voxshift-innovation-u4-policy-v1':
        previous = json.loads(U3_POLICY.read_text())
        validate_policy(previous)
        unchanged = set(previous) - {'schema', 'status', 'pin', 'profiles', 'historical', 'promotion'}
        if any(policy.get(key) != previous[key] for key in unchanged):
            raise ValueError('U4 must preserve all U3 fixture, observer and common policies')
        expected = {**previous['profiles'][-1], 'id': U4_ID,
                    'role': 'only prospectively declared U4 candidate', 'analyzer': 'burg',
                    'relative_diagonal_load_usage': 'unused; zero declared'}
        if policy['profiles'] != [*previous['profiles'], expected] or policy['pin'] != BURG_PIN:
            raise ValueError('Only the single Burg-only U4 candidate is permitted')
        if policy['historical'] != {**previous['historical'],
                                    'u3_reference': str(U3_REFERENCE.relative_to(ROOT)),
                                    'u3_reference_sha256': sha256(U3_REFERENCE)}:
            raise ValueError('Historical U3 identity changed')
        runtime = policy['analyzer_runtime']
        if (runtime['candidate_pin'] != BURG_PIN or runtime['control_pin'] != PIN
                or runtime['candidate_macro'] != 1 or runtime['default_macro'] != 0
                or runtime['macro'] != 'VOXSHIFT_INNOVATION_BURG_ANALYSIS'
                or runtime['candidate_analyzer'] != 'burg'
                or runtime['burg_scratch_capacity'] != 512):
            raise ValueError('U4 runtime/analyzer declaration changed')
        return [U4_ID]
    predecessor = json.loads(POLICY.read_text())
    if policy['schema'] == predecessor['schema']:
        if policy != predecessor:
            raise ValueError('The default U2 policy must remain unchanged')
        return ['u2-w512']
    if policy['schema'] != 'voxshift-innovation-u3-policy-v1':
        raise ValueError('Unknown innovation study policy schema')
    unchanged = set(predecessor) - {'schema', 'status', 'profiles', 'historical'}
    if any(policy.get(key) != predecessor[key] for key in unchanged):
        raise ValueError('U3 must preserve the fixture, gates and all common policies')
    expected = {
        **predecessor['profiles'][1], 'id': U3_ID,
        'role': 'only prospectively declared U3 candidate',
        'relative_diagonal_load': 0., 'reflection_limit': .9995,
    }
    if policy['profiles'] != [*predecessor['profiles'], expected]:
        raise ValueError('Only U1/U2 controls and the single declared U3 are permitted')
    if policy['historical'] != {**predecessor['historical'],
                                'u2_reference': str(U2_REFERENCE.relative_to(ROOT)),
                                'u2_reference_sha256': sha256(U2_REFERENCE)}:
        raise ValueError('The historical U2 reference changed')
    return [U3_ID]


def fixture():
    """Exact original U1 source recipe, level, RNG order, stereo and tail."""
    poles = []
    for center, bw in zip([800, 1600, 3200], [180, 220, 320]):
        p = np.exp(-np.pi * bw / RATE + 2j * np.pi * center / RATE)
        poles.extend([p, p.conjugate()])
    a = np.real(np.poly(poles))
    n = 96000
    t = time_axis(RATE, n)
    white = normal_noise(.2, n, seed=15015)
    voice = sum((tone(t, 110 * h, .02 / h) for h in range(1, 65)))
    noise = signal.lfilter([.00002], a, white)
    voiced = signal.lfilter([.00002], a, voice)
    source = np.column_stack([noise, voiced]).astype('<f4')
    source = np.concatenate([source, np.zeros((48000, 2), dtype='<f4')])
    f, h = signal.freqz([.00002], a, worN=262144, fs=RATE)
    analytic = centers(f, 20 * np.log10(np.maximum(abs(h), 1e-30)), [800, 1600, 3200])
    calibration = [spectrum(source[:, ch], [800, 1600, 3200]) for ch in range(2)]
    qualified = [all(p is not None and abs(12 * np.log2(p['hz'] / target)) <= 1
                     for p, target in zip(channel, [800, 1600, 3200]))
                 for channel in calibration]
    return a, source, {
        'source_sha256': digest_array(source), 'coefficients': a.tolist(),
        'frames': len(source), 'channels': ['noise', 'voice110Hz'],
        'raw_peak': np.max(np.abs(source), axis=0).tolist(), 'analytic_peaks': analytic,
        'source_measured_peaks': calibration, 'source_qualified': all(qualified),
        'channel_source_qualified': dict(zip(['noise', 'voice110Hz'], qualified)),
    }


def prepare(output, policy_path=POLICY):
    policy = json.loads(policy_path.read_text())
    candidates = validate_policy(policy)
    output.mkdir(parents=True, exist_ok=False)
    a, source, data = fixture()
    historical = json.loads(U1_REFERENCE.read_text())
    if policy_path not in [U4_POLICY, U5_POLICY, U6_POLICY, U7_POLICY]:
        assert sha256(HEADER) == policy['historical']['header_sha256']
    assert data['source_sha256'] == historical['fixture']['source_sha256']
    assert data['raw_peak'] == historical['fixture']['raw_peak']
    assert data['source_measured_peaks'] == historical['fixture']['source_measured_peaks']
    frozen = {
        'schema': policy['schema'].replace('-policy-', '-freeze-'), 'policy': policy,
        'policy_path': str(policy_path.relative_to(ROOT)),
        'u1_policy': json.loads(U1_POLICY.read_text()), 'sources': sources(policy_path),
        'fixture': data, 'source_matches_original_u1': True,
        'candidate_ids': candidates,
        'cpu_timing_requested': False, 'candidate_outputs_exist_at_declaration': False,
    }
    if policy_path in [U6_POLICY, U7_POLICY]:
        package = toolchain()
        if package.get('source_commit') != CONDITIONING_PIN or package.get('editable_install'):
            raise ValueError('U6 declaration requires its immutable installed runtime')
        frozen['dsp_lab'] = package
        frozen['shared_headers'] = {str(p.relative_to(get_include())): sha256(p)
                                    for p in sorted(get_include().rglob('*.hpp'))}
        for relative in frozen['sources']:
            destination = output / 'sources' / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, destination)
    write_json(output / 'freeze.json', frozen)
    return output / 'freeze.json'


def gate(errors):
    return all(x is not None and abs(x) <= 1 for x in errors)


def errors(peaks, targets):
    return [float(12 * np.log2(p['hz'] / target)) if p else None
            for p, target in zip(peaks, targets)]


def original_row_preserved(current, original):
    # Preserve every original quality, peak, waveform and terminal-state metric.
    # New explicit source-qualification/warp-selection fields are additive.
    for key in ['arithmetic', 'ratio', 'output_sha256', 'raw_peak',
                'neutral_float_exact', 'stats']:
        if current[key] != original[key]:
            return False
    return all(all(channel[key] == old[key] for key in old)
               for channel, old in zip(current['channels'], original['channels']))



def transfer_gains(snapshots):
    """Descriptive dense complex transfer of actual pre-cutoff active models.

    No continuous-frequency maximum or numerical/stability proof is claimed.
    This measures the component's declared A(q)/A(D) transfer, not a fitted gain.
    """
    f = np.linspace(0., RATE / 2, 131073)
    q = np.exp(-2j * np.pi * f / RATE)
    result = []
    event = next(row for row in snapshots if row['frame_one_based'] == 96004)
    for label in ['left', 'right']:
        state = event[label]
        for index in [state['previous'], state['current']]:
            bank = state['banks'][index]
            if not bank['valid']:
                continue
            coefficients = bank['a']
            lam = bank['lambda']
            d = (q - lam) / (1 - lam * q)
            h = np.polynomial.polynomial.polyval(q, coefficients) / np.polynomial.polynomial.polyval(d, coefficients)
            k = int(np.argmax(np.abs(h)))
            result.append({'channel': label, 'bank_index': index,
                'capture_sample_one_based': bank['capture_sample'],
                'peak_gain_dense_double': float(abs(h[k])),
                'peak_gain_db_dense_double': float(20 * np.log10(abs(h[k]))),
                'peak_hz_dense_double': float(f[k]), 'dc_gain': float(abs(h[0])),
                'nyquist_gain': float(abs(h[-1])),
                'limit': 'Dense double actual-polynomial evaluation; susceptible to cancellation, no continuous maximum or high-precision/stability qualification'})
    return result


def run(freeze_path, output):
    freeze = json.loads(freeze_path.read_text())
    policy_path = ROOT / freeze.get('policy_path', str(POLICY.relative_to(ROOT)))
    if freeze['sources'] != sources(policy_path):
        raise ValueError('Study source changed after prospective declaration')
    policy = freeze['policy']
    if policy != json.loads(policy_path.read_text()):
        raise ValueError('The frozen and selected policies differ')
    if freeze['candidate_ids'] != validate_policy(policy):
        raise ValueError('The frozen candidate list changed')
    tools = toolchain()
    required_pin = CONDITIONING_PIN if policy_path in [U6_POLICY, U7_POLICY] else (BURG_PIN if policy_path in [U4_POLICY, U5_POLICY] else PIN)
    if tools.get('source_commit') != required_pin or tools.get('editable_install'):
        raise ValueError('Requires the immutable non-editable DSP Lab pin')
    legacy_headers = None
    if policy_path in [U4_POLICY, U5_POLICY, U6_POLICY, U7_POLICY]:
        include = Path(get_include()) / 'dsp_lab'
        legacy_headers = {name: sha256(include / name) for name in
                          policy['analyzer_runtime']['legacy_header_sha256']}
        if legacy_headers != policy['analyzer_runtime']['legacy_header_sha256']:
            raise ValueError('The legacy control runtime headers changed from e6')
    output.mkdir(parents=True, exist_ok=False)
    a, source, data = fixture()
    if data != freeze['fixture']:
        raise ValueError('Fixture bytes/levels/qualification changed after freeze')
    historical = json.loads(U1_REFERENCE.read_text())
    report = {
        'schema': policy['schema'].replace('-policy-', '-report-'), 'status': 'running',
        'scope': policy['scope'], 'dsp_lab': tools, 'policy': policy,
        'freeze_sha256': sha256(freeze_path), 'sources': sources(policy_path), 'fixture': data,
        'builds': [], 'settings_readback': [], 'lifecycle': [], 'sample_adapter_safety': [],
        'held_oracle': [], 'spectral': [], 'audio_retained': False,
        'legacy_header_preservation': legacy_headers,
    }

    def save():
        write_json(output / 'summary.json', report)

    save()
    model = output / 'source-model.txt'
    model.write_text(str(len(a) - 1) + '\n' + '\n'.join(format(v, '.17g') for v in a) + '\n')
    report['fixture']['coefficient_sha256'] = sha256(model)
    if sha256(model) != historical['fixture']['coefficient_sha256']:
        raise ValueError('Original independent source model bytes changed')
    source_centers = [p['hz'] if p else target for p, target in
                      zip(data['analytic_peaks'], [800, 1600, 3200])]
    compiler = os.environ.get('CXX', 'c++')
    report['compiler_version'] = subprocess.check_output([compiler, '--version'], text=True)
    diagnostic = normal_noise(.0001, (4096, 2), seed=15016).astype('<f4')
    diagnostic[0] += .001
    diagnostic[-2048:] = 0
    expected = {ratio: [oracle(diagnostic[:, ch], a, ratio) for ch in range(2)]
                for ratio in [.5, 1., 2.]}
    for arithmetic, extra in [('production-default', []), ('contract-off', ['-ffp-contract=off'])]:
        binaries = {}
        strategies = (['legacy', 'burg', 'burg-raw', 'burg-raw-conditioned'] if policy_path in [U6_POLICY, U7_POLICY]
                      else (['legacy', 'burg', 'burg-raw'] if policy_path == U5_POLICY
                            else (['legacy', 'burg'] if policy_path == U4_POLICY else ['legacy'])))
        for strategy in strategies:
            burg = strategy != 'legacy'
            raw_gate = strategy.startswith('burg-raw')
            conditioned = strategy == 'burg-raw-conditioned'
            binary = output / ('innovation-' + arithmetic + (('-' + strategy) if burg else ''))
            flags = ['-std=c++17', '-O2', '-fvisibility=hidden', '-fvisibility-inlines-hidden',
                     '-ffunction-sections', '-fdata-sections', '-Wall', '-Wextra', '-Werror', *extra]
            if burg:
                flags += ['-DVOXSHIFT_INNOVATION_BURG_ANALYSIS=1']
            if raw_gate:
                flags += ['-DVOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE=1']
            if conditioned:
                flags += ['-DVOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING=1']
            if platform.system() == 'Darwin':
                sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
                flags += ['-isystem', sdk + '/usr/include/c++/v1']
            command = [compiler, *flags, '-I' + str(HEADER.parent), '-I' + str(get_include()),
                       str(PROBE), '-o', str(binary)]
            built = subprocess.run(command, capture_output=True, text=True, timeout=120)
            report['builds'].append({
                'arithmetic': arithmetic, 'command': command, 'returncode': built.returncode,
                'compiler_defines': {'VOXSHIFT_INNOVATION_BURG_ANALYSIS': int(burg),
                                     'VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE': int(raw_gate),
                                     **({'VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING': int(conditioned)}
                                        if policy_path in [U6_POLICY, U7_POLICY] else {})},
                'model_strategy': 'burg' if burg else 'autocorrelation-yule-walker',
                'stdout': built.stdout, 'stderr': built.stderr,
                'binary_sha256': sha256(binary) if binary.exists() else None})
            save()
            built.check_returncode()
            binaries[strategy] = binary
        for profile in policy['profiles']:
            name = profile['id']
            binary = binaries['burg-raw-conditioned' if name in U6_IDS else
                              ('burg-raw' if name in [U5_ID, *U7_IDS] else ('burg' if name == U4_ID else 'legacy'))]
            actual_settings = json.loads(subprocess.check_output([str(binary), 'settings', name], text=True))
            expected_settings = {key: profile[key] for key in actual_settings}
            if actual_settings != expected_settings:
                raise ValueError('Compiled profile differs from the frozen declaration')
            report['settings_readback'].append({'arithmetic': arithmetic, 'profile': name,
                                                'actual': actual_settings, 'matched': True})
            if policy_path != POLICY:
                actual_model = json.loads(subprocess.check_output(
                    [str(binary), 'model-settings', name], text=True))
                declared = {**policy['common_model'], **profile}
                if actual_model != {key: declared[key] for key in actual_model}:
                    raise ValueError('Compiled model design differs from the declaration')
                report['settings_readback'][-1]['model_design'] = actual_model
            if policy_path in [U4_POLICY, U5_POLICY, U6_POLICY, U7_POLICY]:
                analyzer = json.loads(subprocess.check_output([str(binary), 'analyzer', name], text=True))
                if analyzer['VOXSHIFT_INNOVATION_BURG_ANALYSIS'] != int(name in [U4_ID, U5_ID, *U6_IDS, *U7_IDS]):
                    raise ValueError('Compiled analyzer differs from frozen profile')
                report['settings_readback'][-1]['analyzer'] = analyzer
            if policy_path in [U5_POLICY, U6_POLICY, U7_POLICY]:
                eligibility = json.loads(subprocess.check_output(
                    [str(binary), 'eligibility', name], text=True))
                if eligibility != {'VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE': int(name in [U5_ID, *U6_IDS, *U7_IDS]),
                                   'minimum_raw_window_energy': policy['common_model']['minimum_windowed_energy']}:
                    raise ValueError('Compiled eligibility gate differs from frozen profile')
                report['settings_readback'][-1]['eligibility'] = eligibility
            if policy_path in [U6_POLICY, U7_POLICY]:
                conditioning = json.loads(subprocess.check_output(
                    [str(binary), 'conditioning', name], text=True))
                expected_conditioning = {'VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING': 0}
                if name in U6_IDS:
                    hz = profile['added_bandwidth_hz']
                    expected_conditioning = {'VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING': 1,
                        'added_bandwidth_hz': hz,
                        'pole_radius_scale': float(np.exp(-np.pi * hz / RATE))}
                if conditioning != expected_conditioning:
                    raise ValueError('Compiled conditioning differs from frozen profile')
                report['settings_readback'][-1]['conditioning'] = conditioning
            for mode, key in [('lifecycle', 'lifecycle'), ('safety', 'sample_adapter_safety')]:
                checked = subprocess.run([str(binary), mode, name], capture_output=True,
                                         text=True, timeout=120)
                report[key].append({
                    'arithmetic': arithmetic, 'profile': name, 'returncode': checked.returncode,
                    'stdout': checked.stdout, 'stderr': checked.stderr,
                    'result': json.loads(checked.stdout) if checked.stdout else None})
                save()
            for ratio in [.5, 1., 2.]:
                stats = output / f'stats-{arithmetic}-{name}-{ratio}.json'
                rendered = render_float32([binary, 'render', name, str(ratio), stats], source)
                held_stats = output / f'held-stats-{arithmetic}-{name}-{ratio}.json'
                held = render_float32([binary, 'fixed', name, str(ratio), model, held_stats], diagnostic)
                absolute = [float(np.max(np.abs(held[:, ch].astype(float) - expected[ratio][ch])))
                            for ch in range(2)]
                oracle_peaks = [float(np.max(abs(ch))) for ch in expected[ratio]]
                report['held_oracle'].append({
                    'arithmetic': arithmetic, 'profile': name, 'ratio': ratio,
                    'input_sha256': digest_array(diagnostic), 'output_sha256': digest_array(held),
                    'max_abs_error': absolute, 'oracle_raw_peak': oracle_peaks,
                    'candidate_raw_peak': np.max(abs(held), axis=0).tolist(),
                    'passed': max(absolute) <= 1e-6 and max(oracle_peaks) <= 1,
                    'stats': json.loads(held_stats.read_text())})
                row = {
                    'arithmetic': arithmetic, 'profile': name, 'ratio': ratio,
                    'output_sha256': digest_array(rendered),
                    'raw_peak': np.max(abs(rendered), axis=0).tolist(),
                    'neutral_float_exact': bool(np.array_equal(rendered.view('u4'), source.view('u4')))
                    if ratio == 1 else None,
                    'stats': json.loads(stats.read_text()), 'channels': [],
                }
                if policy_path in [U6_POLICY, U7_POLICY]:
                    row['cutoff_metrics'] = []
                    for channel in range(2):
                        tail = rendered[96000:, channel]
                        row['cutoff_metrics'].append({
                            'channel': channel, 'whole_output_peak_frame_one_based':
                                int(np.argmax(np.abs(rendered[:, channel]))) + 1,
                            'zero_tail_peak': float(np.max(np.abs(tail))),
                            'zero_tail_peak_frame_one_based': int(np.argmax(np.abs(tail))) + 96001,
                            'first128_zero_tail_peak': float(np.max(np.abs(tail[:128]))),
                            'first_above_unity_frame_one_based':
                                int(np.flatnonzero(np.abs(rendered[:, channel]) > 1)[0]) + 1
                                if np.any(np.abs(rendered[:, channel]) > 1) else None,
                        })
                    if ratio == 2 and name in [U5_ID, *U6_IDS, *U7_IDS]:
                        models_path = output / f'models-{arithmetic}-{name}.json'
                        traced_stats = output / f'models-stats-{arithmetic}-{name}.json'
                        traced = render_float32([binary, 'models', name, str(ratio),
                                                 traced_stats, models_path], source)
                        if not np.array_equal(traced.view('u4'), rendered.view('u4')):
                            raise ValueError('Model tracing changed actual output')
                        if json.loads(traced_stats.read_text()) != row['stats']:
                            raise ValueError('Model tracing changed actual terminal counters')
                        snapshots = json.loads(models_path.read_text())
                        row['actual_model_trace'] = {
                            'output_and_counters_exact': True,
                            'models_sha256': sha256(models_path),
                            'models_file': str(models_path),
                            'actual_f2_models': snapshots,
                            'dense_gain_diagnostics': transfer_gains(snapshots),
                        }
                for ch, label in enumerate(['noise', 'voice110Hz']):
                    literal = [ratio * x for x in source_centers]
                    warped = [RATE / np.pi * np.arctan(ratio * np.tan(np.pi * x / RATE))
                              for x in source_centers]
                    measured = spectrum(rendered[:, ch], literal)
                    literal_error = errors(measured, literal)
                    old_warp_error = errors(measured, warped)
                    warp_measured = spectrum(rendered[:, ch], warped)
                    warp_error = errors(warp_measured, warped)
                    row['channels'].append({
                        'name': label, 'measured_peaks': measured, 'literal_target_hz': literal,
                        'warp_prediction_hz': warped, 'literal_error_semitones': literal_error,
                        'warp_error_semitones': old_warp_error,
                        'literal_gate_passed': gate(literal_error),
                        'warp_gate_passed': gate(old_warp_error),
                        'raw_tail_peak_last_2048': float(np.max(np.abs(rendered[-2048:, ch]))),
                        'source_qualified': data['channel_source_qualified'][label],
                        'warp_selected_peaks': warp_measured,
                        'independent_warp_error_semitones': warp_error,
                        'independent_warp_gate_passed': gate(warp_error),
                    })
                report['spectral'].append(row)
                save()
    report['sources_unchanged'] = freeze['sources'] == sources(policy_path)
    baseline = [row for row in report['spectral'] if row['profile'] == 'u1']
    report['u1_preserved'] = all(original_row_preserved(row, old)
                                 for row, old in zip(baseline, historical['spectral']))
    report['u1_preserved'] = report['u1_preserved'] and len(baseline) == len(historical['spectral'])
    if policy_path != POLICY:
        u2 = json.loads(U2_REFERENCE.read_text())
        controls = [row for row in report['spectral'] if row['profile'] in ['u1', 'u2-w512']]
        report['u2_preserved'] = len(controls) == len(u2['spectral']) and all(
            original_row_preserved(row, old) for row, old in zip(controls, u2['spectral']))
    if policy_path in [U4_POLICY, U5_POLICY, U6_POLICY, U7_POLICY]:
        u3 = json.loads(U3_REFERENCE.read_text())
        controls = [row for row in report['spectral'] if row['profile'] not in [U4_ID, U5_ID, *U6_IDS, *U7_IDS]]
        old_rows = u3['spectral'] if 'spectral' in u3 else u3['u3_rows']
        # Compact maintained U3 evidence contains its six candidate rows only.
        if len(old_rows) == 6:
            controls = [row for row in controls if row['profile'] == U3_ID]
        report['u3_preserved'] = len(controls) == len(old_rows) and all(
            original_row_preserved(row, old) for row, old in zip(controls, old_rows))
    if policy_path in [U5_POLICY, U6_POLICY, U7_POLICY]:
        u4 = json.loads(U4_REFERENCE.read_text())
        controls = [row for row in report['spectral'] if row['profile'] == U4_ID]
        old_rows = u4.get('spectral', u4.get('u4_rows'))
        report['u4_preserved'] = len(controls) == len(old_rows) and all(
            original_row_preserved(row, old) for row, old in zip(controls, old_rows))
    if policy_path in [U6_POLICY, U7_POLICY]:
        u5 = json.loads(U5_REFERENCE.read_text())
        controls = [row for row in report['spectral'] if row['profile'] == U5_ID]
        old_rows = u5['spectral']
        report['u5_preserved'] = len(controls) == len(old_rows) and all(
            original_row_preserved(row, old) for row, old in zip(controls, old_rows))
        identity = [row for row in report['spectral'] if row['profile'] == U6_IDS[0]]
        report['u6_zero_bandwidth_identity'] = len(identity) == len(controls) and all(
            row['output_sha256'] == old['output_sha256']
            and {key: {k: v for k, v in channel.items() if k != 'conditioning'}
                 for key, channel in row['stats'].items()} == old['stats']
            for row, old in zip(identity, controls))
    if policy_path == U7_POLICY:
        u6 = json.loads(U6_REFERENCE.read_text())
        controls = [row for row in report['spectral'] if row['profile'] in U6_IDS]
        old_rows = u6['spectral']
        report['u6_preserved'] = len(controls) == len(old_rows) and all(
            original_row_preserved(row, old) and row['cutoff_metrics'] == old['cutoff_metrics']
            and (row['ratio'] != 2 or all(
                row['actual_model_trace'][key] == old['actual_model_trace'][key]
                for key in ['models_sha256', 'actual_f2_models', 'dense_gain_diagnostics']))
            for row, old in zip(controls, old_rows))
    report['analytic_map_audit'] = historical['analytic_map_audit']
    report['functional_passed'] = (
        all(row['returncode'] == 0 and row['result']['passed'] for key in
            ['lifecycle', 'sample_adapter_safety'] for row in report[key])
        and all(row['passed'] for row in report['held_oracle'])
        and all(row['neutral_float_exact'] for row in report['spectral'] if row['ratio'] == 1)
        and all(channel['audio_failures'] == channel['replay_failures'] == 0
                for row in report['spectral'] for channel in row['stats'].values())
        and report['sources_unchanged'] and report['u1_preserved']
        and report.get('u2_preserved', True) and report.get('u3_preserved', True)
        and report.get('u4_preserved', True) and report.get('u5_preserved', True))
    report['profile_quality'] = []
    for profile in policy['profiles']:
        rows = [row for row in report['spectral'] if row['profile'] == profile['id']]
        report['profile_quality'].append({
            'profile': profile['id'],
            'all_sources_qualified': data['source_qualified'],
            'qualified_noise_literal_gate_passed': all(row['channels'][0]['literal_gate_passed'] for row in rows),
            'qualified_noise_warp_gate_passed': all(row['channels'][0]['independent_warp_gate_passed'] for row in rows),
            'all_channel_literal_gate_passed': data['source_qualified'] and all(
                c['literal_gate_passed'] for row in rows for c in row['channels']),
            'voiced_transform_qualification': 'inconclusive: original voiced source failed qualification',
        })
    if policy_path in [U4_POLICY, U5_POLICY]:
        candidate = U5_ID if policy_path == U5_POLICY else U4_ID
        selected = [row for row in report['spectral'] if row['profile'] == candidate]
        runtime_passed = (
            all(row['returncode'] == 0 and row['result']['passed'] for key in
                ['lifecycle', 'sample_adapter_safety'] for row in report[key]
                if row['profile'] == candidate)
            and all(row['passed'] for row in report['held_oracle'] if row['profile'] == candidate)
            and all(row['neutral_float_exact'] for row in selected if row['ratio'] == 1)
            and all(ch['audio_failures'] == ch['replay_failures'] == 0
                    for row in selected for ch in row['stats'].values())
            and report['sources_unchanged'] and report['u1_preserved']
            and report['u2_preserved'] and report['u3_preserved']
            and report.get('u4_preserved', True) and report.get('u5_preserved', True))
        quality = next(row for row in report['profile_quality'] if row['profile'] == candidate)
        report['candidate_qualification'] = {
            'profile': candidate, 'runtime_functional_passed': runtime_passed,
            'qualified_noise_literal_gate_passed': quality['qualified_noise_literal_gate_passed'],
            'qualified_noise_warp_gate_passed': quality['qualified_noise_warp_gate_passed'],
            'qualified_noise_passed': runtime_passed and quality['qualified_noise_literal_gate_passed']
                                      and quality['qualified_noise_warp_gate_passed'],
            'voiced_transform_qualification': quality['voiced_transform_qualification'],
            'aggregate_functional_meaning': 'unchanged; all profiles including failed historical controls',
        }
    if policy_path in [U6_POLICY, U7_POLICY]:
        report['u6_candidate_qualifications'] = []
        for name in U6_IDS:
            selected = [row for row in report['spectral'] if row['profile'] == name]
            quality = next(row for row in report['profile_quality'] if row['profile'] == name)
            runtime = (all(row['returncode'] == 0 and row['result']['passed']
                           for key in ['lifecycle', 'sample_adapter_safety']
                           for row in report[key] if row['profile'] == name)
                       and all(row['passed'] for row in report['held_oracle'] if row['profile'] == name)
                       and all(row['neutral_float_exact'] for row in selected if row['ratio'] == 1)
                       and all(ch['audio_failures'] == ch['replay_failures'] == 0
                               and ch['conditioning']['failures'] == 0
                               for row in selected for ch in row['stats'].values())
                       and all(report.get(key, False) for key in ['u1_preserved', 'u2_preserved',
                           'u3_preserved', 'u4_preserved', 'u5_preserved', 'sources_unchanged',
                           'u6_zero_bandwidth_identity']))
            report['u6_candidate_qualifications'].append({**quality,
                'runtime_functional_passed': runtime,
                'qualified_noise_passed': runtime and quality['qualified_noise_literal_gate_passed']
                                         and quality['qualified_noise_warp_gate_passed'],
                'level_or_transient_acceptance': 'descriptive only; no new threshold or production claim',
                'held_oracle_scope': 'original generating polynomial held unchanged; tests shared filters, not the fitter-conditioning update'})
    if policy_path == U7_POLICY:
        report['u7_candidate_qualifications'] = []
        for name in U7_IDS:
            selected = [row for row in report['spectral'] if row['profile'] == name]
            quality = next(row for row in report['profile_quality'] if row['profile'] == name)
            runtime = (all(row['returncode'] == 0 and row['result']['passed']
                           for key in ['lifecycle', 'sample_adapter_safety']
                           for row in report[key] if row['profile'] == name)
                       and all(row['passed'] for row in report['held_oracle'] if row['profile'] == name)
                       and all(row['neutral_float_exact'] for row in selected if row['ratio'] == 1)
                       and all(ch['audio_failures'] == ch['replay_failures'] == 0
                               for row in selected for ch in row['stats'].values())
                       and all(report.get(key, False) for key in ['u1_preserved', 'u2_preserved',
                           'u3_preserved', 'u4_preserved', 'u5_preserved', 'u6_preserved',
                           'sources_unchanged', 'u6_zero_bandwidth_identity']))
            report['u7_candidate_qualifications'].append({**quality,
                'runtime_functional_passed': runtime,
                'qualified_noise_passed': runtime and quality['qualified_noise_literal_gate_passed']
                                         and quality['qualified_noise_warp_gate_passed'],
                'level_or_transient_acceptance': 'descriptive only; no new threshold or production claim',
                'held_oracle_scope': 'original generating polynomial held unchanged; shared-filter oracle does not qualify lower-order identification'})
    report['promotion'] = policy['promotion']
    report['status'] = 'complete'
    save()
    print(json.dumps({key: report[key] for key in
                      ['status', 'functional_passed', 'u1_preserved', 'profile_quality']}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    preparer = sub.add_parser('prepare')
    preparer.add_argument('--output', type=Path, required=True)
    preparer.add_argument('--policy', type=Path, default=POLICY,
                          help='Prospective policy; default preserves the U2 comparison')
    runner = sub.add_parser('run')
    runner.add_argument('--freeze', type=Path, required=True)
    runner.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'prepare':
        print(prepare(args.output.resolve(), args.policy.resolve()))
    else:
        run(args.freeze.resolve(), args.output.resolve())


if __name__ == '__main__':
    main()
