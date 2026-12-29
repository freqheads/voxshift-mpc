"""Classify only the six approved, already-local development input copies.

Default freezes the plan without decoding audio; execution requires its hash.
Existing DSP Lab owns decoding and YIN. VoxShift owns this diagnostic policy.
"""
from pathlib import Path
import argparse
import collections
import gzip
import json
import math
import sys
import time
import warnings

import numpy as np
import scipy
from dsp_lab import audio, pitch
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT=Path(__file__).resolve().parents[3]
OWN=ROOT/'evidence/blocked-pitch/dropout42'
MANIFEST=ROOT/'measurements/pitch-guard-inputs/clip-manifest.json'
PLAN=OWN/'development6-input-pitch-plan01/plan.json'
OUTPUT=OWN/'development6-input-pitch01'
PRIVATE=Path('/private/tmp/voxshift-dropout42-development6-input-pitch01')
SELECTED=tuple('splice-%02d'%i for i in range(1,7))
POLICY=dict(rate=44100,window_frames=3528,hop_frames=441,fmin=65.,fmax=1000.,
    threshold=.15,rms_floor=1e-6,high_confidence=.90,active_input_dbfs=-45.,
    near110_hz_inclusive=[105.,115.],high_search_boundary_hz_inclusive=[950.,1000.],
    large_adjacent_jump_cents_minimum=600.,near_octave_jump_cents_inclusive=[1050.,1350.],
    channels=[0,1],phase_limit_seconds=120.,
    final_tail='One remaining fragment after last full support, if any, is retained as inconclusive_insufficient_80ms_support; no short-window YIN',
    gaps='No interpolation or adjacent-jump bridge across inconclusive supports',
    scope='Raw input periodicity classifier, not ground truth or runtime tracker replication')


def require(value,message):
    if not value: raise ValueError(message)


def records():
    manifest=json.loads(MANIFEST.read_text())
    chosen={r['id']:r for r in manifest['records'] if r['id'] in SELECTED}
    require(set(chosen)==set(SELECTED),'Exact six development IDs required')
    return chosen


def binding():
    require(sys.flags.isolated and sys.dont_write_bytecode,'Use isolated -I -B tools')
    require(Path(sys.prefix).resolve()==Path('/private/tmp/voxshift-worker41-loading-tools-env'),'Use qualified offline tools environment')
    sources={}
    for source_id,r in sorted(records().items()):
        p=Path(r['local_path'])
        require(p.is_relative_to(MANIFEST.parent) and r['exact_copy_verified'] and r['copy_complete_before_local_header_or_audio_read'],'Preverified local copy required')
        require(sha256(p)==r['local_sha256'] and p.stat().st_size==r['local_size'],'Copied file identity changed')
        probe=r['local_probe'];n=probe['frames']
        require((probe['sample_rate'],probe['channels'],probe['bits_per_sample'],probe['container'])==(44100,2,24,'RIFF/WAVE'),'Exact native44100 stereo PCM24 header record required')
        full=(n-3528)//441+1;tail=n-((full-1)*441+3528)
        require(full>0 and 0<=tail<441,'Window/tail accounting failed')
        sources[source_id]=dict(sha256=r['local_sha256'],bytes=r['local_size'],frames=n,
            channels=2,complete_windows_per_channel=full,final_tail_frames=tail,
            all_records_per_channel=full+int(tail>0))
    return dict(schema='voxshift-development6-input-pitch-plan-v1',policy=POLICY,sources=sources,
        acquisition_manifest_sha256=sha256(MANIFEST),recipe_sha256=sha256(__file__),
        tools=dict(python=str(Path(sys.executable).absolute()),toolchain=toolchain(),
            numpy_version=np.__version__,scipy_version=scipy.__version__,
            pitch_module_sha256=sha256(pitch.__file__),audio_module_sha256=sha256(audio.__file__),
            method='Existing offline tools snapshot; not fresh Git installation'),
        decode='Maintained read_stereo reads RIFF header despite extension; left-aligned PCM24 int32 divided by 2**31, no peak normalization/resampling/crop/mix',
        excluded_file_ids=['splice-07','splice-08'],private_rows=str(PRIVATE/'window-rows.jsonl.gz'),
        no_audio_written=True,repository_policy='Generic IDs and aggregate counts only; no time/pitch rows or original filenames',
        no_ground_truth_claim=True,no_fitting_or_pitch_reselection=True,device_action=False)


def main():
    started=time.monotonic()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true');parser.add_argument('--approved-plan-sha256')
    args=parser.parse_args();bound=binding()
    if not args.execute:
        PLAN.parent.mkdir(exist_ok=False);write_json(PLAN,bound)
        print(json.dumps(dict(status='plan_only_before_audio_decode',plan_sha256=sha256(PLAN),sources=bound['sources'])))
        return
    require(args.approved_plan_sha256 and sha256(PLAN)==args.approved_plan_sha256 and json.loads(PLAN.read_text())==bound,'Exact approved plan required')
    OUTPUT.mkdir(exist_ok=False);PRIVATE.mkdir(exist_ok=False)
    report=dict(schema='voxshift-development6-input-pitch-aggregates-v1',status='started',
        plan_sha256=sha256(PLAN),sources={},ground_truth=False,no_audio_written=True,
        raw_rows_private_for_active_trace_alignment=True,all_windows_and_tails_accounted=False,device_action=False,timing_scored=False)
    rows_path=PRIVATE/'window-rows.jsonl.gz'
    try:
        with gzip.open(rows_path,'wt') as stream:
            for source_id,r in sorted(records().items()):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter('always');source=audio.read_stereo(Path(r['local_path']),sample_rate=44100)
                ident=bound['sources'][source_id]
                require(source.shape==(ident['frames'],2) and np.isfinite(source).all(),'Decoded source shape/finite mismatch')
                source_report=dict(decode_warning_count=len(caught),channels={});report['sources'][source_id]=source_report
                for channel in [0,1]:
                    count=collections.Counter();previous=None
                    for index in range(ident['complete_windows_per_channel']):
                        require(time.monotonic()-started<120.,'Declared120second phase bound exceeded')
                        start=index*441;stop=start+3528
                        y=pitch.yin_f0(source[start:stop,channel],44100,fmin=65.,fmax=1000.,threshold=.15,rms_floor=1e-6)
                        active=y['rms']>=10**(-45/20);high=bool(active and y['voiced'] and y['confidence']>=.90);hz=y['frequency_hz']
                        delta=1200*math.log2(hz/previous) if high and previous is not None else None
                        flags=dict(near110=bool(high and 105<=hz<=115),high_search_boundary=bool(high and 950<=hz<=1000),
                            selected_below110=bool(high and hz<110),selected_at_or_above110=bool(high and hz>=110),
                            adjacent_valid_pair=delta is not None,adjacent_large_jump=bool(delta is not None and abs(delta)>=600),
                            adjacent_near_octave_jump=bool(delta is not None and 1050<=abs(delta)<=1350),
                            adjacent_selected110_crossing=bool(delta is not None and ((previous>=110)!=(hz>=110))))
                        classification='high_confidence_active_periodicity' if high else 'inconclusive'
                        row=dict(schema='voxshift-development6-private-input-pitch-window-v1',source_id=source_id,channel=channel,
                            kind='full_window',window_index=index,start_frame=start,stop_frame=stop,center_frame=start+1764,
                            yin_voiced=y['voiced'],yin_reason=y['reason'],frequency_hz=hz,confidence=y['confidence'],rms=y['rms'],
                            candidates=y['candidates'],classification=classification,active_input=active,adjacent_selected_cents=delta,**flags)
                        stream.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
                        count['all_records']+=1;count['complete_windows']+=1;count[classification]+=1;count['yin_reason_'+y['reason']]+=1
                        count['active_input_windows']+=int(active);count['inconclusive_low_input_level']+=int(not active)
                        count['inconclusive_active_no_threshold_minimum']+=int(active and not y['voiced'])
                        count['inconclusive_active_below_confidence_cutoff']+=int(active and y['voiced'] and not high)
                        for k,v in flags.items():count[k]+=int(v)
                        previous=hz if high else None
                    tail=ident['final_tail_frames']
                    if tail:
                        row=dict(schema='voxshift-development6-private-input-pitch-window-v1',source_id=source_id,channel=channel,
                            kind='final_tail',window_index=ident['complete_windows_per_channel'],
                            start_frame=ident['frames']-tail,stop_frame=ident['frames'],
                            classification='inconclusive_insufficient_80ms_support',yin_evaluated=False,frames=tail)
                        stream.write(json.dumps(row,separators=(',',':'))+'\n')
                        count['all_records']+=1;count['inconclusive']+=1;count['inconclusive_insufficient_80ms_support']+=1;count['final_tail_frames']+=tail
                    require(count['all_records']==ident['all_records_per_channel'] and count['complete_windows']==ident['complete_windows_per_channel'],'Missing windows/tail')
                    require(count['inconclusive']+count['high_confidence_active_periodicity']==count['all_records'],'Classification accounting failed')
                    source_report['channels'][str(channel)]=dict(count);write_json(OUTPUT/'result.json',report)
                del source
        require(binding()==bound,'Input/manifest/tools changed during classification')
        report.update(status='six_development_sources_all_windows_and_tails_classified',all_windows_and_tails_accounted=True,
            private_rows=dict(path=str(rows_path),sha256=sha256(rows_path),bytes=rows_path.stat().st_size),
            private_retention='Active root trace alignment; delete after explicit release',reserved07_08_file_bytes_opened=False)
    except BaseException as error:
        (PRIVATE/'failure.txt').write_text(repr(error)+'\n')
        report.update(status='failure_retained',error_class=type(error).__name__,auto_skip=False)
        raise RuntimeError('Development input classification failed; details retained privately') from None
    finally:
        report['elapsed_seconds']=time.monotonic()-started;write_json(OUTPUT/'result.json',report)
    print(json.dumps(dict(status=report['status'],private_rows=str(rows_path))))


if __name__=='__main__':main()
