"""Audit retained filter checks and import-only maintenance; never render audio."""
from pathlib import Path
import argparse,json,math,sys
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import run_case

ROOT=Path(__file__).resolve().parents[2]
RUNNER=ROOT/'tests/test_realtime_analysis_band.py'
PROBE=ROOT/'tests/realtime_analysis_band_probe.cpp'
ENGINE=ROOT/'plugins/VoxShift/src/LowLatencyVoiceEngine.h'
RATES={8000,44100,48000,96000,192000}


def identity(path):
    return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    output=parser.parse_args().output.resolve();output.mkdir(parents=True,exist_ok=False)
    inputs=[ROOT/'evidence'/('analysis-band70-15k-run%02d'%i)/'result.json' for i in (1,2,3)]
    attempts=[json.loads(p.read_text()) for p in inputs];passed=attempts[2]
    if not (passed['status']=='passed' and passed['sources_unchanged'] and passed['owned_workspace_removed']):
        raise ValueError('Run03 complete/source/cleanup gates failed')
    for path in (RUNNER,PROBE):
        snapshot=inputs[2].parent/'executed-sources'/path.name
        if sha256(snapshot)!=passed['source_sha256'][str(path)]:raise ValueError('Executed source snapshot mismatch')
    if sha256(PROBE)!=passed['source_sha256'][str(PROBE)]:raise ValueError('Executed C++ probe changed')
    for path,digest in passed['source_sha256'].items():
        if Path(path)!=RUNNER and sha256(path)!=digest:raise ValueError('Executed source/header changed: '+path)
    rows=[];responses=[];transports=[]
    for attempt,path in zip(attempts,inputs):
        if not attempt['owned_workspace_removed'] or Path(attempt['owned_workspace']).exists():raise ValueError('Owned scratch remains')
        rows.append(dict(source=identity(path),status=attempt['status'],error=attempt.get('error'),
            build_returncodes=[b['returncode'] for b in attempt['builds']],
            probe_returncodes=[r['returncode'] for r in attempt['runs']],owned_workspace_removed=True))
    if rows[0]['build_returncodes']!=[1] or rows[0]['probe_returncodes']:
        raise ValueError('Run01 no longer matches retained compile failure')
    if rows[1]['build_returncodes']!=[0] or rows[1]['probe_returncodes']!=[-6]:
        raise ValueError('Run02 no longer matches retained prepare exception')
    if len(passed['runs'])!=2 or len(passed['builds'])!=2:raise ValueError('Two FP policies required')
    for run in passed['runs']:
        d=run['result']
        if run['returncode']!=0 or not d['passed']:raise ValueError('Passing probe result changed')
        if {r['rate'] for r in d['response']}!=RATES or len(d['response'])!=5:raise ValueError('Five response rates required')
        for r in d['response']:
            if not (r['passed'] and r['mono_stereo_coefficients_exact'] and r['two_sections_per_active_chain']
                and r['highpass_hz']==70 and r['lowpass_hz']==min(15000,r['rate']*.475)
                and r['corner_amplitude_tolerance']==2.e-6
                and abs(r['hp_corner_magnitude']-math.sqrt(.5))<2.e-6
                and abs(r['lp_corner_magnitude']-math.sqrt(.5))<2.e-6
                and r['below_band_magnitude']<.07 and r['above_band_magnitude']<.3):
                raise ValueError('Response assertion failed')
            responses.append(dict(contraction=run['contraction'],**r))
        expected={(rate,policy,shift) for rate in RATES for policy in ('legacyMid','stableEnergyChannel') for shift in (0,-12,12)}
        actual={(r['rate'],r['policy'],r['pitch_formant_semitones']) for r in d['transport']}
        if len(d['transport'])!=30 or expected!=actual:raise ValueError('Full transport grid missing')
        for r in d['transport']:
            if not all(r[k] for k in ('passed','raw_fullband_bits_exact','zero_output_queue','reset_clears_filters_history',
                'reset_silence_exact','restart_current_sample','finite_safe','nonidentity_model_exercised','active_analysis_policy_only')):
                raise ValueError('Transport assertion failed')
            if r['pitch_formant_semitones']==0:
                if not r['identity_applicable'] or not r['identity_current_output_exact']:raise ValueError('Neutral exact-current claim failed')
            elif r['identity_applicable'] or not r['periodic_peak']>1.e-6:raise ValueError('Nonidentity model not exercised')
            transports.append(dict(contraction=run['contraction'],**r))
    patch=ROOT/'research/blocked-pitch/worker41/heap_setup_consumer.patch'
    hunks=[];chunk=None;additions=0
    for line in patch.read_text().splitlines(True):
        if line.startswith('@@'):
            if chunk is not None:hunks.append(''.join(chunk))
            chunk=[]
        elif chunk is not None:
            if line.startswith(('+',' ')):
                chunk.append(line[1:]);additions+=int(line.startswith('+'))
    if chunk is not None:hunks.append(''.join(chunk))
    live=ENGINE.read_text()
    if additions!=31 or len(hunks)!=3 or not all(live.count(hunk)==1 for hunk in hunks):
        raise ValueError('Original31-line heap patch postimages not preserved literally')
    # Deliberately make importing resource fail in the child: module import and
    # --help must still succeed without entering the POSIX-only test body.
    code='import importlib.util,sys; sys.modules["resource"]=None; p=sys.argv[1]; s=importlib.util.spec_from_file_location("analysis_band_import_only",p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print("import_ok_without_resource")'
    imports=[]
    for name,argv in [('module_import',[sys.executable,'-I','-B','-c',code,str(RUNNER)]),
        ('help',[sys.executable,'-I','-B',str(RUNNER),'--help'])]:
        r=run_case(argv,capture_output=True,text=True,timeout=15)
        imports.append(dict(name=name,argv=argv,returncode=r.returncode,stdout=r.stdout,stderr=r.stderr));r.check_returncode()
    docs=[ROOT/'docs/REALTIME_RENDERER.md',ROOT/'docs/ROLLING100_ADAPTIVE_ANALYSIS.md']
    for path in docs:
        text=path.read_text()
        if not all(t in text for t in ('70 Hz','15000','80 Hz','10 kHz')):raise ValueError('Current/historical band docs missing')
    result=dict(schema='voxshift-analysis-band70-15k-independent-audit-v1',status='passed',attempts=rows,
        result03=identity(inputs[2]),executed_sources_manifest=identity(inputs[2].parent/'executed-sources/manifest.json'),
        maintained_runner=identity(RUNNER),executed_probe=identity(PROBE),live_engine=identity(ENGINE),
        response_assertions=len(responses),transport_assertions=len(transports),neutral_exact_cases=sum(r['identity_applicable'] for r in transports),
        shifted_model_cases=sum(not r['identity_applicable'] for r in transports),
        corner_error_max=max(max(abs(r['hp_corner_magnitude']-math.sqrt(.5)),abs(r['lp_corner_magnitude']-math.sqrt(.5))) for r in responses),
        original_heap31_literal_postimages=dict(patch=identity(patch),hunks=3,additions=31,preserved=True),
        import_only_maintenance=imports,docs=[identity(p) for p in docs],
        limits=['Full-band raw means every written latest sample and final128 history samples matched supplied finite synthetic input; no analysis filter was inserted into those histories.',
            'Neutral gain1/mix1/drive0 output matches each current stereo input sample bitwise at five rates; this is an independent neutral no-queue observation.',
            'Nonidentity±12 proves raw-history preservation and nonzero actual periodic processing, not pitch/formant accuracy or full-band output spectral equality.',
            'Reported zero output queue is distinct from transformed response, acquisition delay and physical monitoring latency.',
            'Silence assertions cover reset followed by128 zeros; they do not qualify long unreset Stop/Play recovery.',
            'No timing, callback misses, concurrent project, ARM/MPC, listening, load-crash or production qualification.',
            'Two setup failures remain failed and retained; run03 uses the documented backend flags and one-low-note-period preparation.',
            'Executed run03 Python source is preserved; maintained runner differs only in documented POSIX import/help maintenance. No DSP cases were repeated.'])
    write_json(output/'audit.json',result)
    print(json.dumps(dict(path=str(output/'audit.json'),sha256=sha256(output/'audit.json'),transport=len(transports),responses=len(responses))))


if __name__=='__main__':main()
