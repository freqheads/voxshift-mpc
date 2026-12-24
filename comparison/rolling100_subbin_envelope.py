"""Source-only, held-spectrum VoxShift envelope interpolation counterfactual.

This is not an engine replacement. DSP Lab supplies source signals, actual
capture transport, disposable storage, harmonic/F0 metrics and provenance;
SciPy supplies established interpolation. This file owns only experiment policy.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
import scipy
from scipy.interpolate import CubicSpline, KroghInterpolator

from dsp_lab.cpp import get_include
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

from rolling100_development import fixtures
from realtime_validation import capture, digest, resonances

PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
HEADER = '35b1834148c4a2e87a3d44b5e06a2a6619b1d2f12fd301c99280a4bfab34e76d'
NAMES = ('steady65', 'steady110', 'steady220')
RATE, FRAMES, FIRST, LAST = 48000, 57600, 19200, 40800
VARIANTS = ('linear', 'local-log-quadratic', 'natural-log-cubic')

ACCESSOR = r'''
namespace vox {
struct RealtimeEngineTestAccess {
 static void spectrum(const RealtimeEngine& e,const char* path){
  FILE* f=std::fopen(path,"w");if(!f)std::abort();
  const auto& g=e.generations_[std::size_t(e.current_)];const auto& m=g.channel[0];
  std::fprintf(f,"{\"source_hz\":%.17g,\"capture_sample\":%llu,\"table_size\":%d,\"maximum_harmonic\":%d,\"phase_offset\":%.17g,\"magnitude_floor\":%.17g,\"coefficients\":[",
   g.sourceHz,(unsigned long long)g.captureSample,g.tableSize,g.maximumHarmonic,g.phaseOffset,m.magnitudeFloor);
  for(int h=0;h<=g.maximumHarmonic;++h)
   std::fprintf(f,"%s[%.17g,%.17g]",h?",":"",m.spectrum[h].real(),m.spectrum[h].imag());
  std::fprintf(f,"]}\n");if(std::fclose(f))std::abort();
 }
};
}
'''


def interpolate(variant, knots, logs, query):
    """Apply this frozen envelope policy using SciPy/NumPy implementations.

    Query and knot coordinates are source harmonic indices. All profiles hold
    endpoint values outside significant source support. Quadratic uses the
    nearest knot and its two neighbors, centered before SciPy Lagrange fitting;
    ties choose the lower knot. No target centers or generating envelope enter.
    """
    query = np.asarray(query, dtype=np.float64)
    if variant == 'linear':
        return np.interp(query, knots, logs)
    clipped = np.clip(query, knots[0], knots[-1])
    if variant == 'natural-log-cubic':
        return CubicSpline(knots, logs, bc_type='natural', extrapolate=False)(clipped)
    if variant != 'local-log-quadratic':
        raise ValueError('Unknown declared interpolation variant')
    if len(knots) < 3:
        return np.interp(query, knots, logs)
    upper = np.clip(np.searchsorted(knots, clipped), 1, len(knots)-1)
    lower = upper-1
    nearest = np.where(clipped-knots[lower] <= knots[upper]-clipped, lower, upper)
    centers = np.clip(nearest, 1, len(knots)-2)
    result = np.empty_like(clipped)
    for j in np.unique(centers):
        selected = centers == j
        # The plugin policy selects neighboring source lines. SciPy owns the
        # actual quadratic construction/evaluation; there is no runtime copy.
        polynomial = KroghInterpolator(knots[j-1:j+2]-knots[j], logs[j-1:j+2])
        result[selected] = polynomial(clipped[selected]-knots[j])
    return result


def render(snapshot, variant, pitch_st, formant_st):
    """Hold ONE measured source spectrum; synthesize its periodic target only.

    Common FFT scale is2048, regardless of captured cycle size. Source phases
    and source offset are retained. Oscillator starts at declared zero phase;
    no delay/gain/phase fit and no fresh innovation or adaptation is simulated.
    """
    coefficients = np.asarray(snapshot['coefficients'], dtype=np.float64)
    coefficients = coefficients[:,0] + 1j*coefficients[:,1]
    magnitudes = np.abs(coefficients)
    active = np.flatnonzero(magnitudes[1:] >= snapshot['magnitude_floor'])+1
    active = active[(magnitudes[active] > 0)]
    if len(active) < 3:
        raise ValueError('Declared source needs at least three significant lines')
    logs = np.log(magnitudes[active])
    P, F = 2**(pitch_st/12), 2**(formant_st/12)
    h = active[active*P*snapshot['source_hz'] < RATE/2]
    source_envelope = np.maximum(np.exp(np.log(magnitudes[h])), snapshot['magnitude_floor'])
    targets = coefficients[h]/source_envelope*np.exp(interpolate(variant,active,logs,h*P/F))
    if P == F:
        # Mathematical identity calibration is retained separately below;
        # do not introduce an output normalization or fitted correction.
        identity_error = float(np.max(np.abs(targets-coefficients[h])))
    else:
        identity_error = None
    t = time_axis(RATE, FRAMES)
    body = np.full(FRAMES, coefficients[0].real/2048.)
    for index, value in zip(h, targets):
        frequency = index*P*snapshot['source_hz']
        phase = np.angle(value) + 2*np.pi*index*snapshot['phase_offset']
        body += tone(t+(phase+np.pi/2)/(2*np.pi*frequency),frequency,2*abs(value)/2048.)
    grid = np.linspace(active[0], active[-1], 4097)
    dense = interpolate(variant,active,logs,grid)
    return stereo(body).astype(np.float32), {
        'significant_source_lines':len(active), 'rendered_harmonics':len(h),
        'integer_knot_log_error_max':float(np.max(np.abs(interpolate(variant,active,logs,active)-logs))),
        'same_ratio_coefficient_error_absolute_max':identity_error,
        'dense_interpolated_envelope_peak':float(np.exp(np.max(dense))),
        'measured_source_envelope_peak':float(np.max(magnitudes[active])),
        'dense_peak_above_measured_peak_db':float(20/np.log(10)*(np.max(dense)-np.max(logs))),
        'dense_log_min':float(np.min(dense)), 'dense_log_max':float(np.max(dense)),
        'target_coefficient_peak_common2048':float(np.max(np.abs(targets))),
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-freeze',type=Path,required=True)
    parser.add_argument('--candidate-report',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    package=toolchain()
    if package.get('source_commit')!=PIN or package.get('editable_install'):
        raise ValueError('Use the published noneditable efad DSP Lab environment')
    parent=args.candidate_freeze.resolve().parent
    original=json.loads(args.candidate_freeze.read_text())
    old=json.loads(args.candidate_report.read_text())
    if original['frozen_headers']!={p.name:sha256(p) for p in (parent/'source').glob('*.h')}:
        raise ValueError('Candidate source archive differs from its freeze')
    if sha256(parent/'rolling100_050_candidate_probe.cpp')!=original['frozen_probe_sha256']:
        raise ValueError('Candidate probe differs from its freeze')
    if old['freeze_sha256']!=sha256(args.candidate_freeze):
        raise ValueError('Candidate actual-stream report belongs to another freeze')
    if sha256(parent/'source/LowLatencyVoiceEngine.h')!=HEADER:
        raise ValueError('Expected released046/054 source snapshot')
    if original['policy']['profile']['envelopeProfile']!='r4SignificantLines' or original['policy']['profile']['stabilizeTargetPhase']:
        raise ValueError('Expected source-origins R4 profile')
    data=fixtures()
    if {name:digest(data[name]['audio']) for name in NAMES}!={name:original['fixtures'][name]['sha256'] for name in NAMES}:
        raise ValueError('Original source fixture bytes changed')
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    frozen=out/'freeze001';frozen.mkdir()
    shutil.copytree(parent/'source',frozen/'source')
    probe=(parent/'rolling100_050_candidate_probe.cpp').read_text()
    probe='#define VOXSHIFT_REALTIME_TEST_ACCESS 1\n'+probe
    probe=probe.replace('int main(int argc,char** argv){',ACCESSOR+'\nint main(int argc,char** argv){')
    anchor='const auto s=engine.stems();'
    if probe.count(anchor)!=1:raise ValueError('Probe anchor changed')
    probe=probe.replace(anchor,anchor+'\n        if(i==24000)vox::RealtimeEngineTestAccess::spectrum(engine,(std::string(argv[7])+".snapshot.json").c_str());')
    (frozen/'probe.cpp').write_text(probe)
    shutil.copy2(__file__,frozen/'rolling100_subbin_envelope.py')
    policy={
        'schema':'voxshift-rolling100-subbin-envelope-policy-v1',
        'objective':'Source-only held-periodic-spectrum envelope interpolation identification. No full-engine/runtime/latency/quality promotion.',
        'variants':list(VARIANTS), 'quadratic':'Nearest source knot plus adjacent significant knots; deterministic lower tie; centered SciPy Krogh interpolating polynomial. Constant endpoint continuation.',
        'cubic':'SciPy CubicSpline natural boundary; constant endpoint continuation outside knot span.',
        'source_snapshots':{'sources':list(NAMES),'frame':24000,'actual_settings':original['policy']['profile'],'controls':'P0,F0,mode0,Drive0,Mix1,Gain1,Bypassoff,Linkoff'},
        'grid':original['policy']['grid'], 'rate':RATE,'frames':FRAMES,'formant_window':[FIRST,LAST],
        'source_qualification':'Unchanged056 ideal calibration/identifiable indices, before any candidate interpolation results.',
        'thresholds':{'pitch_cents':25.,'formant_semitones':1.},
        'yin':original['policy']['yin'],
        'oscillator':'Held measured source C_h common2048 scale and phase_offset, oscillator zero phase at frame0; do not fit phase/gain/delay/polarity.',
        'limits':['Only one steady snapshot per source; no source adaptation/innovation/gain-state/output Drive or wrapper is modeled.', 'No actual revised engine, vocal, listening, CPU, device or transformed-response claim.','Interpolation may overshoot; all peaks/extra resonances/raw levels retained.'],
        'candidate_freeze_sha256':sha256(args.candidate_freeze),'candidate_report_sha256':sha256(args.candidate_report),
        'sources':{str(p.relative_to(frozen)):sha256(p) for p in frozen.rglob('*') if p.is_file()},
        'fixtures':{name:digest(data[name]['audio']) for name in NAMES},
        'dsp_lab':package,'scipy_version':scipy.__version__,'numpy_version':np.__version__,
    }
    write_json(frozen/'freeze.json',policy) # BEFORE compiler, captures or candidate interpolation.
    run=out/'run001';run.mkdir()
    sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
    binary=run/'probe'
    command=[os.environ.get('CXX','c++'),'-std=c++17','-O2','-fvisibility=hidden','-fvisibility-inlines-hidden','-ffunction-sections','-fdata-sections','-isystem',str(sdk/'usr/include/c++/v1'),'-I'+str(frozen/'source'),'-I'+str(get_include()),str(frozen/'probe.cpp'),'-o',str(binary)]
    built=subprocess.run(command,capture_output=True,text=True,timeout=90)
    (run/'compile.log').write_text(built.stdout+built.stderr)
    if built.returncode:raise RuntimeError(built.stderr)
    report={'schema':'voxshift-rolling100-subbin-envelope-report-v1','status':'running','freeze_sha256':sha256(frozen/'freeze.json'),'build':{'argv':command,'binary_sha256':sha256(binary)},'snapshots':{},'profiles':{}}
    write_json(run/'summary.json',report)
    with audio_workspace() as work:
        for name in NAMES:
            _,_,_,meta=capture(binary,Path(work),run/'observations',name+'-p+0f+0',data[name]['audio'],0,0)
            previous=next(c for c in old['cases'] if c['id']==name+'-p+0f+0')
            exact={k:meta[k]==previous['metadata'][k] for k in ['audio_sha256','stems_sha256','observations_sha256']}
            if not all(exact.values()):raise RuntimeError('Accessor changed actual source engine')
            snapshot=json.loads(Path(meta['command'][7]+'.snapshot.json').read_text())
            report['snapshots'][name]={'actual_streams_byteexact':exact,'metadata':meta,'snapshot':snapshot}
            write_json(run/'summary.json',report)
    for variant in VARIANTS:
        rows=[];report['profiles'][variant]=rows
        for name in NAMES:
            for p,f in policy['grid']:
                audio,diagnostics=render(report['snapshots'][name]['snapshot'],variant,p,f)
                observation=yin_f0(audio,RATE,start_frame=FIRST,stop_frame=LAST,**policy['yin'])
                peaks=resonances(audio,observation['frequency_hz'],FIRST,LAST)
                calibration=original['ideal_formant_calibration'][f'{name}:{p},{f}']
                errors=[float(12*np.log2(a/b)) for a,b in zip(peaks['centers_hz'],calibration['true_centers_hz'])]
                gate=(len(errors)==3 and all(abs(errors[i])<=1 for i in calibration['identifiable_indices'])) if calibration['qualified'] else None
                expected=report['snapshots'][name]['snapshot']['source_hz']*2**(p/12)
                cents=None if observation['frequency_hz'] is None else float(1200*np.log2(observation['frequency_hz']/expected))
                rows.append({'id':f'{name}-p{p:+d}f{f:+d}','raw_peak':float(np.max(np.abs(audio))),'raw_rms':float(np.sqrt(np.mean(audio.astype(float)**2))),'audio_sha256':digest(audio),'pitch':{k:observation[k] for k in ['frequency_hz','voiced','confidence','reason']},'pitch_error_cents':cents,'pitch_gate':cents is not None and abs(cents)<=25,'formants':peaks,'formant_errors_st':errors,'formant_gate':gate,'source_calibrated_indices':calibration['identifiable_indices'],'interpolation':diagnostics})
                write_json(run/'summary.json',report)
        print(variant,[(v,sum(r['formant_gate'] is v for r in rows)) for v in [True,False,None]],flush=True)
    report['source_files_unchanged']=policy['sources']=={str(p.relative_to(frozen)):sha256(p) for p in frozen.rglob('*') if p.is_file() and p.name!='freeze.json'}
    report['status']='complete_counterfactual_only'
    report['counts']={name:{'formants':{label:sum(r['formant_gate'] is v for r in rows) for label,v in [('pass',True),('fail',False),('unqualified',None)]},'pitch_pass':sum(r['pitch_gate'] for r in rows),'raw_peak':max(r['raw_peak'] for r in rows)} for name,rows in report['profiles'].items()}
    write_json(run/'summary.json',report)
    print(json.dumps(report['counts'],indent=2))
    return 0 if report['source_files_unchanged'] else 1


if __name__=='__main__':raise SystemExit(main())
