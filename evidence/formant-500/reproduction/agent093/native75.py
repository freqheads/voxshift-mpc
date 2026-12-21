#!/usr/bin/env python3
"""F500 finalist static two-knob policy; DSP Lab owns hosting and measurements.

This is supplementary own-native functional evidence. No reference plugin,
reserved input, source tuning, per-case alignment, gain fit, or normalization.
Run only against at most three exact publicly sealed finalist binaries.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import math
from pathlib import Path
import shutil
import traceback

import numpy as np
from scipy.io import wavfile

from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import harmonic_levels, rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import linear_fade, stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[4]
HOST = ROOT/'comparison/candidate_host.py'
RATE, BLOCK = 48000, 128
STEPS = (-12, -6, 0, 6, 12)
FREQUENCIES = (125, 250, 500)
STEADY = (48000, 144000)  # 0.75..2.75 s relative to body onset at 0.25 s.
DEFAULTS = dict(Output=0, Pitch=0, Formant=0, Link=0, Mode=0, Drive=0, Mix=100, Bypass=0)


def policy():
    """Return detached plugin-owned settings; creates no files or processes."""
    return {
        'schema': 'voxshift-f500-native75-static-v2',
        'status': 'prepared_before_first_finalist_static_capture',
        'objective': 'Own-native two-knob functional audio, separate from reference fidelity',
        'rate': RATE, 'block': BLOCK, 'rows_per_finalist': 75,
        'pitch_semitones': list(STEPS), 'formant_semitones': list(STEPS),
        'input_f0_hz': list(FREQUENCIES), 'controls': dict(DEFAULTS),
        'body_seconds': 3., 'leading_seconds': .25, 'tail_seconds': 1.,
        'body_rms_dbfs_before_fades': -18., 'body_linear_edge_fade_seconds': .01,
        'steady_frames': list(STEADY), 'static_channels': 'identical left/right',
        'input_envelope': '.03*exp(-v/9000)+exp(-.5*((v-800)/180)^2)+.7*exp(-.5*((v-1600)/240)^2)+.5*exp(-.5*((v-3200)/360)^2)',
        'input_harmonics': '1..floor(.45*48000/input_f0)',
        'input_gain': '10^(-18/20)/sqrt(.5*sum(E(k*input_f0)^2)); fixed before fades',
        'input_phase': 'cosines via shared sine primitive at t+1/(4*k*f0)',
        'yin': {'fmin_hz': 30., 'fmax_hz': 2200., 'threshold': .15,
                'rms_floor': 1e-6, 'selection': 'first below-threshold descending local minimum; no target frequency'},
        'audio_pitch_abs_error_limit_cents': 20.,
        'cross_formant_pitch_range_limit_cents': 10.,
        'shape': {'input_f0_hz': [125,250], 'band_hz': [200.,8000.],
                  'floor_dbfs': -100., 'shift_grid_st': [-18.,18.,.01],
                  'loss': 'mean square adjacent-harmonic dB difference error; no fitted gain',
                  'minimum_harmonics': 12, 'shape_rms_limit_db': 6.,
                  'near_optimal_loss_margin_db2': .25, 'near_optimal_width_limit_st': 1.,
                  'desired_shift_abs_error_limit_st': 1.,
                  'cross_pitch_shift_range_limit_st': 1.},
        'calibration': {'frames': 48000, 'impulse_frame': 12000,
                        'impulse_linear_amplitudes': [.25,-.125],
                        'reported_and_measured_delays': 'both retained; no compensation'},
        'timing': 'fresh process/instance; all controls before mains-on; no warmup discarded',
        'audio_retention': 'all native75/calibration audio retained locally after independent finite/readback/hash verification; never Git',
        'failures': 'preserve all partial owned scratch before cleanup; no overwrite/retry/replacement',
        'capture_manifest': 'finite physical and normalized readbacks; exact source/binary/runtime, rate/block/frames/program/reset/normalization and no compensation',
        'provenance': 'reuse formant500_capture.compiled_project public source/build/compiler checks; rehash all frozen and retained files after capture',
        'scope_limits': [
            'YIN alternatives remain visible; confidence is periodicity, not octave certainty.',
            'Selected-estimate pitch/error gates do not independently adjudicate every alternative minimum.',
            'No live private clock/anchor/read/stencil/overlap telemetry in ordinary candidate_host.',
            'Missing telemetry and ambiguity policy prevent an all-properties native75 pass.',
            'Independent historical ABI/state/invalid/stereo/transition/rate/level gates remain separate.',
            'No reference-fidelity, listening, MPC/resource-budget, install or release verdict.'],
    }


def envelope(frequency):
    """Known synthetic input magnitude shape, arbitrary common linear units."""
    v = np.asarray(frequency, dtype=float)
    return (.03*np.exp(-v/9000)+np.exp(-.5*((v-800)/180)**2)
            +.7*np.exp(-.5*((v-1600)/240)**2)+.5*np.exp(-.5*((v-3200)/360)**2))


def profile(f0):
    """Build the frozen 204000-frame stereo float32 input, without output fitting."""
    if f0 not in FREQUENCIES:
        raise ValueError('Only the declared three input fundamentals are supported')
    time = time_axis(RATE, 3*RATE)
    harmonics = np.arange(1, math.floor(.45*RATE/f0)+1)
    magnitudes = envelope(harmonics*f0)
    gain = 10**(-18/20)/np.sqrt(.5*np.sum(magnitudes**2))
    body = sum(tone(time+1/(4*k*f0), k*f0, amplitude=amplitude)
               for k, amplitude in zip(harmonics,magnitudes))*gain
    body *= linear_fade(time, 3., .01)
    source = np.zeros((204000,2), dtype=np.float32)
    source[12000:156000] = stereo(body)
    return source


def shape_measure(frequencies, levels_db):
    """Estimate the declared envelope displacement from adjacent harmonic levels.

    Inputs are same-length finite 1-D arrays in Hz and dBFS, already on actual
    output harmonics. Retains all search losses and clamped/raw levels. No
    audio, delay, polarity or gain is fitted. Raises ValueError on malformed
    arrays; sparse or ambiguous spectra return a failed confidence result.
    """
    frequencies, levels = np.asarray(frequencies,float), np.asarray(levels_db,float)
    if (frequencies.ndim != 1 or frequencies.shape != levels.shape
            or not np.isfinite(frequencies).all() or not np.isfinite(levels).all()
            or np.any(np.diff(frequencies) <= 0)):
        raise ValueError('Expected matching finite increasing harmonic frequencies and levels')
    selected = (frequencies >= 200)&(frequencies <= 8000)
    frequencies, raw = frequencies[selected], levels[selected]
    clamped = np.maximum(raw,-100.)
    grid = np.arange(-1800,1801,dtype=float)/100
    result = {'frequencies_hz': frequencies.tolist(), 'raw_levels_dbfs': raw.tolist(),
              'clamped_levels_dbfs': clamped.tolist(), 'harmonic_count': len(frequencies),
              'shift_grid_st': grid.tolist(), 'loss_curve_db2': [],
              'shift_st': None, 'shape_rms_db': None, 'near_optimal_width_st': None,
              'confidence_pass': False}
    if len(frequencies) < 2:
        return result
    predicted_db = 20*np.log10(envelope(frequencies[None,:]/2**(grid[:,None]/12)))
    losses = np.mean((np.diff(predicted_db,axis=1)-np.diff(clamped)[None,:])**2,axis=1)
    best = int(np.argmin(losses))
    near = grid[losses <= losses[best]+.25]
    width, shape_rms = float(near[-1]-near[0]), float(np.sqrt(losses[best]))
    result.update(loss_curve_db2=losses.tolist(), shift_st=float(grid[best]),
                  shape_rms_db=shape_rms, near_optimal_width_st=width,
                  confidence_pass=bool(len(frequencies)>=12 and shape_rms<=6 and width<=1))
    return result


def measure_audio(output, f0, pitch, formant):
    """Measure one ordinary native output; no target limits the shared F0 search."""
    from dsp_lab.pitch import yin_f0
    if (output.shape != (204000,2) or output.dtype != np.float32
            or not np.isfinite(output).all()):
        raise ValueError('Expected the full finite 204000-frame native stereo float32 output')
    analysis = yin_f0(output,RATE,fmin=30,fmax=2200,threshold=.15,rms_floor=1e-6,
                      start_frame=STEADY[0],stop_frame=STEADY[1],channel=0)
    expected = f0*2**(pitch/12)
    measured = analysis['frequency_hz']
    error = None if measured is None else float(1200*np.log2(measured/expected))
    result = {'yin': analysis, 'expected_f0_hz': expected,
              'selected_f0_error_cents': error,
              'selected_f0_pitch_gate': bool(error is not None and abs(error)<=20),
              'full_peak': float(np.max(np.abs(output))),
              'full_rms': rms(output,dtype=np.float64),
              'dc': np.mean(output.astype(float),axis=0).tolist(),
              'identical_input_output_channel_max_difference': float(np.max(np.abs(output[:,0]-output[:,1]))),
              'startup_peak': float(np.max(np.abs(output[:STEADY[0]]))),
              'tail_peak': float(np.max(np.abs(output[156000:]))),
              'time': {'input_frames': 204000, 'output_frames': len(output),
                       'input_seconds': 4.25, 'output_seconds': len(output)/RATE,
                       'same_duration': len(output) == 204000,
                       'source_cursor_increment': 'unavailable in ordinary audio host; not inferred from duration'},
              'envelope': None, 'envelope_shift_gate': None,
              'normal_clock_telemetry': 'unavailable; no all-properties gate pass'}
    if f0 in (125,250):
        result['envelope_shift_gate'] = False
        if measured is not None:
            count = int(8000//measured)
            levels = harmonic_levels(output,measured,RATE,start_frame=STEADY[0],
                                      stop_frame=STEADY[1],max_harmonics=count,channel=0)
            shape = shape_measure(np.arange(1,len(levels)+1)*measured,levels)
            result['envelope'] = shape
            result['envelope_shift_gate'] = bool(shape['confidence_pass']
                                                  and abs(shape['shift_st']-formant)<=1)
    return result


def aggregate(rows):
    """Keep every row and require complete five-cell groups for independence."""
    if len(rows) != 75 or {(r['f0'],r['pitch'],r['formant']) for r in rows} != {
            (f,p,s) for f in FREQUENCIES for p in STEPS for s in STEPS}:
        raise ValueError('The complete exact 75-cell matrix is required')
    pitch_groups, envelope_groups = [], []
    for f0 in FREQUENCIES:
        for pitch in STEPS:
            cells = [r for r in rows if r['f0']==f0 and r['pitch']==pitch]
            frequencies = [r['measurements']['yin']['frequency_hz'] for r in cells]
            complete = all(f is not None for f in frequencies)
            spread = float(1200*np.log2(max(frequencies)/min(frequencies))) if complete else None
            pitch_groups.append({'f0':f0,'pitch':pitch,'range_cents':spread,
                                 'pass':bool(complete and spread<=10)})
        if f0 in (125,250):
            for formant in STEPS:
                cells = [r for r in rows if r['f0']==f0 and r['formant']==formant]
                shapes = [r['measurements']['envelope'] for r in cells]
                complete = all(s is not None and s['confidence_pass'] for s in shapes)
                shifts = [s['shift_st'] for s in shapes] if complete else []
                spread = float(max(shifts)-min(shifts)) if complete else None
                envelope_groups.append({'f0':f0,'formant':formant,'range_st':spread,
                                        'pass':bool(complete and spread<=1)})
    return {'selected_estimate_pitch_rows_pass':all(r['measurements']['selected_f0_pitch_gate'] for r in rows),
            'envelope_rows_pass':all(r['measurements']['envelope_shift_gate'] for r in rows if r['f0']!=500),
            'cross_formant_pitch':pitch_groups,'cross_pitch_envelope':envelope_groups,
            'all_requested_native75_properties_pass':False,
            'remaining_properties':['private clock/anchor/read/overlap telemetry and release-audio equivalence',
                                    'explicit adjudication of octave-ambiguous alternate minima',
                                    'named automation/history/stereo/reset/block/rate diagnostics']}


def validate_manifest(manifest, candidate, controls, frames):
    """Enforce this VoxShift host's complete static capture contract.

    Physical-unit tolerance is 1e-4 and normalized tolerance 1e-6, matching
    the inherited host. Nonfinite readbacks always fail. Metadata cannot
    prove audio pitch, clock state, source-time progression or causality.
    """
    expected = {'plugin_sha256': candidate['binary_sha256'], 'settings': controls,
                'sample_rate': RATE, 'block_size': BLOCK, 'frames': frames,
                'program': 0, 'reset': 'fresh instance; controls before mains-on',
                'host_latency_compensation': False, 'normalization': 'none',
                'dsp_lab': toolchain()}
    for key, value in expected.items():
        if key not in manifest or manifest[key] != value:
            raise ValueError('Capture manifest mismatch: '+key)
    if (isinstance(manifest.get('reported_latency_samples'), bool)
            or not isinstance(manifest.get('reported_latency_samples'), int)
            or manifest['reported_latency_samples'] < 0):
        raise ValueError('Invalid reported latency')
    from candidate_host import PARAMETERS
    if set(manifest['readback']) != set(controls):
        raise ValueError('Capture readback control inventory mismatch')
    for name, lower, upper in PARAMETERS:
        record = manifest['readback'][name]
        actual, normalized = float(record['units']), float(record['normalized'])
        target = (controls[name]-lower)/(upper-lower)
        if (not math.isfinite(actual) or not math.isfinite(normalized)
                or abs(actual-controls[name]) > 1e-4 or abs(normalized-target) > 1e-6):
            raise ValueError('Capture readback mismatch: '+name)


def preflight(args):
    """Check only public files before creating output or loading native code.

    The seal supplies one to three exact T005..T084 candidates plus the compiler
    attestation already used by the F500 capture adapter. Its compiled_project
    function checks complete plugin.json/src inventory, definitions, SDK argv
    and source/build/compiler/binary linkage. This function never calls the
    fresh-validation attestation or resolves a private manifest/reference path.

    Runtime is a separately frozen, noneditable packaged environment. Root's
    reviewed source/wheel binding remains an external declaration. A local
    unpublished experiment may explicitly declare ca4c8fa5-base plus a frozen
    source archive and patch, without inventing a published source commit.
    Its full dependency inventory and package report are hashed here.
    Missing files propagate; malformed or changed declarations raise ValueError.
    Returns the public seal, detached runtime and deduplicated path/hash records.
    """
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError('Output must be new')
    sys.path.insert(0,str(ROOT/'comparison'))
    from formant200_validation import checked_file
    from formant300_validation import dependency_paths
    from formant500_capture import compiled_project
    seal_path = checked_file({'path':str(args.seal),'sha256':args.seal_sha})
    sealed = json.loads(seal_path.read_text())
    candidates = sealed['candidates']
    if not str(sealed['status']).startswith('frozen') or not 1 <= len(candidates) <= 3:
        raise ValueError('Require at most three frozen public finalists')
    runtime = json.loads(args.runtime_record.read_text())
    if runtime['dsp_lab'] != toolchain() or runtime['dsp_lab'].get('editable'):
        raise ValueError('Require the independently frozen packaged functional runtime')
    # A wheel install has no editable direct URL. Reject editable origin even
    # if a caller omitted that flag from the public runtime object.
    import importlib.metadata
    distribution = importlib.metadata.distribution('freqheads-dsp-lab')
    origin = json.loads(distribution.read_text('direct_url.json') or '{}')
    if origin.get('dir_info', {}).get('editable'):
        raise ValueError('Editable installed package is not a final runtime')
    if runtime['functional_policy_sha256'] != sha256(__file__):
        raise ValueError('Functional policy differs from frozen runtime declaration')
    source_records = []
    if runtime.get('source_kind') == 'unpublished_patch':
        if (runtime.get('source_commit') is not None or runtime.get('published') is not False
                or runtime.get('base_commit') != 'ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634'):
            raise ValueError('Unpublished local runtime must declare exact base and no new commit/publication')
        package = json.loads(checked_file(runtime['package_report']).read_text())
        if (package['base_commit'] != runtime['base_commit'] or package['published'] is not False
                or package['wheel'] != runtime['wheel']
                or package['all_old_package_bytes_unchanged'] is not True
                or package['old_package_module_and_resource_count'] != 38):
            raise ValueError('Unpublished runtime source/package compatibility declaration differs')
        source_records.extend([runtime['source_archive'], runtime['source_patch']])
    else:
        commit = runtime.get('source_commit')
        if (not isinstance(commit, str) or len(commit) != 40
                or any(c not in '0123456789abcdef' for c in commit)):
            raise ValueError('Runtime source commit must be a full lowercase Git identity')
    checked_file(runtime['wheel'])
    if origin.get('archive_info', {}).get('hashes', {}).get('sha256') != runtime['wheel']['sha256']:
        raise ValueError('Installed wheel origin differs from frozen wheel')
    dependencies = runtime['dependency_files']
    declared = [str(Path(r['path']).resolve()) for r in dependencies]
    if len(set(declared)) != len(declared) or set(declared) != {str(p) for p in dependency_paths()}:
        raise ValueError('Functional runtime/dependency inventory is incomplete or repeated')
    compiler_record = sealed['compiler_attestation']
    compiler = json.loads(checked_file(compiler_record).read_text())
    records = [{'path':str(seal_path),'sha256':args.seal_sha},
               {'path':str(args.runtime_record),'sha256':sha256(args.runtime_record)},
               {'path':str(Path(__file__).resolve()),'sha256':sha256(__file__)},
               runtime['wheel'], *source_records, *dependencies, compiler_record,
               {'path':compiler['compiler_path'],'sha256':compiler['compiler_sha256']},
               {'path':compiler['backend_path'],'sha256':compiler['backend_sha256']},
               compiler['sdk_settings']]
    if 'package_report' in runtime:
        records.append(runtime['package_report'])
    names, binaries = [], []
    for candidate in candidates:
        name = candidate['candidate_id']; names.append(name)
        if not (isinstance(name,str) and name.startswith('T') and name[1:].isdigit()
                and 5<=int(name[1:])<=84 and name==f'T{int(name[1:]):03}'):
            raise ValueError('Only exact current T005..T084 finalists are allowed')
        binaries.append(candidate['binary_sha256'])
        records.extend(compiled_project(candidate, compiler, name))
    if len(set(names)) != len(names) or len(set(binaries)) != len(binaries):
        raise ValueError('Repeated finalist identity or exact binary')
    unique = {}
    for record in records:
        path = str(checked_file(record))
        if path in unique and unique[path] != record['sha256']:
            raise ValueError('Conflicting frozen file identities')
        unique[path] = record['sha256']
    return sealed, runtime, [{'path':p,'sha256':h} for p,h in sorted(unique.items())]


def execute(args):
    """Capture the exact 75 rows and calibration once, retaining all local audio.

    args requires seal/seal_sha, output and runtime_record. Preflight completes
    before any output or native process. A created run always retains a terminal
    report; failures retain the entire partial owned audio workspace, exception
    traceback and row identity. No retry, overwrite or successful partial report.
    Independent finite WAV reread and whole-run file rehash precede completion.
    Host-double tests exercise this same loop with DSP Lab subprocess transport;
    they provide no native/plugin evidence.
    """
    sealed, runtime, records = preflight(args)
    from formant200_validation import checked_file
    candidates = sealed['candidates']
    args.output.mkdir(parents=True,exist_ok=False)
    report={'policy':policy(),'seal_sha256':args.seal_sha,'runtime':runtime,
            'script_sha256':sha256(__file__),'status':'running','processors':{},
            'capture_attempts':0,'completed_captures':0,'current_case':None,
            'all_requested_functional_properties_pass':False,'new_reserved_access':False}
    write_json(args.output/'policy.json',report['policy'])
    write_json(args.output/'report.json',report)

    def capture(candidate, source, controls, case):
        report['current_case'] = case.name
        report['capture_attempts'] += 1
        write_json(args.output/'report.json',report)
        case.mkdir()
        config={'plugin':candidate['binary'],'rate':RATE,'block':BLOCK,'controls':controls}
        write_json(case/'config.json',config)
        try:
            output=render_float32([sys.executable,'-B',HOST,case/'config.json',case/'manifest.json'],source)
            wavfile.write(case/'output.wav',RATE,output)
            reread=read_float32_stereo(case/'output.wav',RATE)
            manifest=json.loads((case/'manifest.json').read_text())
            validate_manifest(manifest,candidate,controls,len(source))
            if not np.array_equal(output,reread) or len(output)!=len(source):
                raise ValueError('Independent audio identity mismatch: '+case.name)
            report['completed_captures'] += 1
            return reread,manifest
        except BaseException as error:
            write_json(case/'adapter-failure.json',{'status':'failed_no_retry',
                'case':case.name,'type':type(error).__name__,'message':str(error),
                'traceback':traceback.format_exc()})
            raise

    def retain(case):
        destination=args.output/case.name
        if destination.exists() or destination.is_symlink():
            raise FileExistsError('Retained capture destination already exists')
        shutil.move(str(case),str(destination))
        records.extend({'path':str(p),'sha256':sha256(p)}
                       for p in destination.iterdir() if p.is_file())

    with audio_workspace() as temporary:
        scratch=Path(temporary)
        try:
            sources={f0:profile(f0) for f0 in FREQUENCIES}
            input_dir=args.output/'inputs';input_dir.mkdir()
            for f0,source in sources.items():
                path=input_dir/(str(f0)+'.wav')
                wavfile.write(path,RATE,source)
                if not np.array_equal(read_float32_stereo(path,RATE),source):
                    raise ValueError('Independent static input identity mismatch')
            impulse=np.zeros((48000,2),np.float32);impulse[12000]=[.25,-.125]
            wavfile.write(input_dir/'calibration.wav',RATE,impulse)
            if not np.array_equal(read_float32_stereo(input_dir/'calibration.wav',RATE),impulse):
                raise ValueError('Independent calibration input identity mismatch')
            records.extend({'path':str(p),'sha256':sha256(p)} for p in input_dir.iterdir())
            for candidate in candidates:
                name=candidate['candidate_id'];result={'identity':candidate,'rows':[]}
                report['processors'][name]=result
                case=scratch/(name+'-calibration')
                audio,manifest=capture(candidate,impulse,DEFAULTS,case)
                result['calibration']={
                    'reported_latency_samples':manifest['reported_latency_samples'],
                    'neutral_peak_delay_samples':[int(np.argmax(np.abs(audio[:,ch])))-12000 for ch in range(2)],
                    'input_sha256':sha256(input_dir/'calibration.wav'),
                    'output_sha256':sha256(case/'output.wav'),
                    'manifest_sha256':sha256(case/'manifest.json')}
                write_json(case/'calibration.json',result['calibration']);retain(case)
                for f0 in FREQUENCIES:
                    for pitch in STEPS:
                        for formant in STEPS:
                            identifier=f'{name}-f0{f0}-p{pitch}-f{formant}'
                            case=scratch/identifier
                            controls={**DEFAULTS,'Pitch':pitch,'Formant':formant}
                            reread,manifest=capture(candidate,sources[f0],controls,case)
                            if manifest['reported_latency_samples']!=result['calibration']['reported_latency_samples']:
                                raise ValueError('Reported latency differs from independent neutral calibration')
                            row={'id':identifier,'f0':f0,'pitch':pitch,'formant':formant,
                                 'input_sha256':sha256(input_dir/(str(f0)+'.wav')),
                                 'output_sha256':sha256(case/'output.wav'),
                                 'capture_manifest_sha256':sha256(case/'manifest.json'),
                                 'reported_latency_samples':manifest['reported_latency_samples'],
                                 'measurements':measure_audio(reread,f0,pitch,formant)}
                            write_json(case/'measurements.json',row)
                            retain(case)
                            result['rows'].append(row)
                            write_json(args.output/'report.json',report)
                result['aggregate']=aggregate(result['rows'])
            for record in records:
                checked_file(record)
            report['status']='complete_selected_estimate_audio_properties_only'
            report['checked_artifacts_unchanged']=True
            report['current_case']=None
            write_json(args.output/'checked-artifacts.json',records)
            report['checked_artifacts_sha256']=sha256(args.output/'checked-artifacts.json')
            write_json(args.output/'report.json',report)
            return report
        except BaseException as error:
            report['status']='failed_no_retry'
            report['error']={'type':type(error).__name__,'message':str(error),
                             'traceback':traceback.format_exc()}
            try:
                shutil.move(str(scratch),str(args.output/'failed-audio-workspace'))
                report['partial_audio_retained']=True
            except BaseException as retention_error:
                report['partial_audio_retained']=False
                report['retention_error']=str(retention_error)
                # Filesystem failure is explicit; never claim retained audio
                # when the shared workspace cannot be moved to its owner.
            write_json(args.output/'report.json',report)
            write_json(args.output/'failure.json',report)
            raise

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',action='store_true')
    parser.add_argument('--seal',type=Path)
    parser.add_argument('--seal-sha')
    parser.add_argument('--runtime-record',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.plan:
        print(json.dumps(policy(),indent=2));return
    if any(getattr(args,key) is None for key in ('seal','seal_sha','runtime_record','output')):
        parser.error('Require --seal --seal-sha --runtime-record --output, or --plan')
    execute(args)


if __name__=='__main__':
    main()
