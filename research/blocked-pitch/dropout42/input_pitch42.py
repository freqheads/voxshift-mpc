"""Offline classification of original Mac-local input using existing DSP Lab YIN.

Default freezes a source/input/tool/policy plan only. --execute requires that
exact reviewed plan hash. No audio generation, resampling, fitting or device API.
"""
from pathlib import Path
import argparse
import collections
import gzip
import json
import math
import sys
import time

import numpy as np
import scipy
from dsp_lab import audio, pitch
from dsp_lab.provenance import sha256, toolchain, write_json

REPO = Path(__file__).resolve().parents[3]
OWN = REPO/'evidence/blocked-pitch/dropout42'
PLAN = OWN/'input-pitch-plan01/plan.json'
OUTPUT = OWN/'input-pitch01'
PRIVATE = Path('/private/tmp/voxshift-dropout42-input-pitch01')
BASELINE = OWN/'vocals-baseline02/result.json'
POLICY = dict(rate=48000, window_frames=3840, hop_frames=480, fmin=65., fmax=1000.,
    threshold=.15, rms_floor=1e-6, high_confidence=.90, active_input_dbfs=-45.,
    near110_hz_inclusive=[105.,115.], high_search_boundary_hz_inclusive=[950.,1000.],
    large_adjacent_jump_cents_minimum=600., near_octave_jump_cents_inclusive=[1050.,1350.],
    channels=[0,1], complete_windows_only=True, phase_limit_seconds=120.,
    no_interpolation_across_inconclusive_windows=True,
    private_window_rows=True, repository_window_rows=False,
    scope='Raw full-band stationary-window classifier; not ground truth or rolling filtered tracker replication')


def require(value, message):
    if not value:
        raise ValueError(message)


def binding():
    require(sys.flags.isolated and sys.dont_write_bytecode, 'Use isolated -I -B tools')
    require(Path(sys.prefix).resolve() == Path('/private/tmp/voxshift-worker41-loading-tools-env'), 'Use qualified offline tools environment')
    baseline = json.loads(BASELINE.read_text())
    require(baseline['status']=='eight_actual_sdk_vocal_baselines_complete', 'Completed native vocal baseline required')
    sources = {}
    for source_id in ('vocal-0','vocal-1'):
        name = source_id+'.wav'
        path = REPO/'measurements/vocal-inputs'/name
        expected = baseline['input_identities'][name]
        require(sha256(path)==expected['sha256'] and path.stat().st_size==expected['bytes'], 'Original source identity differs')
        frames = {row['frames'] for row in baseline['cases'] if row['input']==name}
        require(len(frames)==1, 'Baseline frame identity differs')
        frames = frames.pop()
        require(frames==192000, 'Exact native48k source length required')
        sources[source_id] = dict(**expected, frames=frames,channels=2,
            complete_windows_per_channel=(frames-POLICY['window_frames'])//POLICY['hop_frames']+1,
            trailing_incomplete_frames=(frames-POLICY['window_frames'])%POLICY['hop_frames'])
    return dict(schema='voxshift-dropout42-input-pitch-plan-v1', policy=POLICY,
        source_ids=sources, baseline_receipt_sha256=sha256(BASELINE), recipe_sha256=sha256(__file__),
        tools=dict(python=str(Path(sys.executable).absolute()), toolchain=toolchain(),
            method='Existing offline tools snapshot; not fresh Git installation', numpy_version=np.__version__,
            scipy_version=scipy.__version__, pitch_module_sha256=sha256(pitch.__file__),
            audio_module_sha256=sha256(audio.__file__)),
        private_rows=str(PRIVATE/'window-rows.jsonl.gz'), no_audio_written=True,
        no_ground_truth_claim=True, no_pitch_reselection_or_fitting=True,
        repository_policy='Nonidentifying aggregate counts only; no private pitch/time sequence in Git',
        runtime_equivalence=False, MPC_44100_qualification=False)


def main():
    started = time.monotonic()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--approved-plan-sha256')
    args=parser.parse_args()
    actual=binding()
    if not args.execute:
        require(not args.approved_plan_sha256, 'Plan-only takes no execution approval')
        PLAN.parent.mkdir(exist_ok=False)
        write_json(PLAN,actual)
        print(json.dumps(dict(status='plan_only_no_pitch_analysis',plan_sha256=sha256(PLAN),sources=actual['source_ids'])))
        return
    require(args.approved_plan_sha256 and sha256(PLAN)==args.approved_plan_sha256,'Exact approved plan hash required')
    require(json.loads(PLAN.read_text())==actual,'Source/tools/policy/recipe binding changed')
    OUTPUT.mkdir(exist_ok=False)
    PRIVATE.mkdir(exist_ok=False)
    report=dict(schema='voxshift-dropout42-input-pitch-aggregates-v1',status='started',
        plan_sha256=sha256(PLAN),sources={},all_windows_accounted=False,
        ground_truth=False, private_rows_retention='Active for root source-clock trace alignment; remove after root release',
        no_audio_written=True, device_action=False, timing_scored=False)
    private_rows=PRIVATE/'window-rows.jsonl.gz'
    try:
        with gzip.open(private_rows,'wt') as stream:
            for source_id,identity in actual['source_ids'].items():
                source=audio.read_float32_stereo(REPO/'measurements/vocal-inputs'/(source_id+'.wav'),sample_rate=48000)
                require(source.shape==(identity['frames'],2) and np.isfinite(source).all(),'Original source shape/finite mismatch')
                source_summary={}
                report['sources'][source_id]=source_summary
                for channel in POLICY['channels']:
                    counts=collections.Counter();previous=None
                    for index,start in enumerate(range(0,len(source)-POLICY['window_frames']+1,POLICY['hop_frames'])):
                        require(time.monotonic()-started<POLICY['phase_limit_seconds'],'Declared120second diagnostic bound exceeded')
                        stop=start+POLICY['window_frames']
                        observed=pitch.yin_f0(source[start:stop,channel],48000,fmin=65.,fmax=1000.,threshold=.15,rms_floor=1e-6)
                        active=observed['rms']>=10**(POLICY['active_input_dbfs']/20.)
                        high=bool(observed['voiced'] and observed['confidence']>=POLICY['high_confidence'] and active)
                        hz=observed['frequency_hz']
                        near=bool(high and 105.<=hz<=115.)
                        edge=bool(high and 950.<=hz<=1000.)
                        delta=None
                        if high and previous is not None:
                            delta=1200.*math.log2(hz/previous)
                        octave=bool(delta is not None and 1050.<=abs(delta)<=1350.)
                        large=bool(delta is not None and abs(delta)>=600.)
                        threshold_crossing=bool(delta is not None and ((previous>=110.) != (hz>=110.)))
                        classification='high_confidence_active_periodicity' if high else 'inconclusive'
                        row=dict(schema='voxshift-dropout42-private-input-pitch-window-v1',source_id=source_id,
                            channel=channel,window_index=index,start_frame=start,stop_frame=stop,
                            center_frame=start+POLICY['window_frames']//2,
                            frequency_hz=hz,confidence=observed['confidence'],rms=observed['rms'],
                            yin_voiced=observed['voiced'],yin_reason=observed['reason'],candidates=observed['candidates'],
                            active_input=active,classification=classification,near110=near,high_search_boundary=edge,
                            adjacent_selected_cents=delta,adjacent_large_jump=large,adjacent_near_octave_jump=octave,
                            adjacent_selected110_crossing=threshold_crossing)
                        stream.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
                        counts['all_windows']+=1;counts['yin_reason_'+observed['reason']]+=1
                        counts['active_input_windows']+=int(active);counts[classification]+=1
                        counts['inconclusive_low_input_level']+=int(not active)
                        counts['inconclusive_active_no_threshold_minimum']+=int(active and not observed['voiced'])
                        counts['inconclusive_active_below_confidence_cutoff']+=int(active and observed['voiced'] and not high)
                        counts['near110_high_confidence_active']+=int(near)
                        counts['high_search_boundary_high_confidence_active']+=int(edge)
                        counts['selected_below110_high_confidence_active']+=int(high and hz<110.)
                        counts['selected_at_or_above110_high_confidence_active']+=int(high and hz>=110.)
                        counts['adjacent_valid_pairs']+=int(delta is not None)
                        counts['adjacent_large_jump_markers']+=int(large)
                        counts['adjacent_near_octave_jump_markers']+=int(octave)
                        counts['adjacent_selected110_crossing_markers']+=int(threshold_crossing)
                        previous=hz if high else None
                    require(counts['all_windows']==identity['complete_windows_per_channel'],'Missing/extra windows')
                    require(counts['high_confidence_active_periodicity']+counts['inconclusive']==counts['all_windows'],'Classification accounting failed')
                    source_summary['channel'+str(channel)]=dict(counts)
                    write_json(OUTPUT/'result.json',report)
                del source
        require(binding()==actual,'Original source/tool identity changed during classification')
        report.update(status='all_native48k_input_windows_classified',all_windows_accounted=True,
            private_rows=dict(path=str(private_rows),sha256=sha256(private_rows),bytes=private_rows.stat().st_size),
            scalar_rows_only=True,no_audio_or_pitch_sequence_in_repository=True)
    except BaseException as error:
        report.update(status='failure_retained',error=repr(error),auto_skip=False)
        raise
    finally:
        report['elapsed_seconds']=time.monotonic()-started
        write_json(OUTPUT/'result.json',report)
    print(json.dumps(dict(status=report['status'],all_windows_accounted=True,private_rows=str(private_rows))))


if __name__=='__main__':
    main()
