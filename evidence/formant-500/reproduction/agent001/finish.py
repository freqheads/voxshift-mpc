"""Compact narrative and retained code snapshots for F500 agent001."""
from pathlib import Path
import json,shutil,sys
import numpy as np
sys.path.insert(0,'/private/tmp/voxshift-f500-agent001')
import probe
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import harmonic_components
from dsp_lab.provenance import write_json,sha256
OUT=probe.OUT;DEST=probe.DEST

def main():
 r=json.loads((OUT/'report.json').read_text());c=json.loads((OUT/'config.json').read_text());old=json.loads((OUT/'existing-F400-analysis.json').read_text())
 drift=[]
 for x in r['contrasts']:
  # Post-capture explanatory stationarity check: no new fitting or acquisition.
  if x['control']!='B088' and x['role']=='reference':continue
  case=OUT/x['id'];base=OUT/f"baseline-F{x['formant']:+d}-{x['control']}"
  leaf='reference/output.wav' if x['role']=='reference' else 'candidate.wav'
  a=read_float32_stereo(case/leaf,48000);b=read_float32_stereo(base/leaf,48000);phases=[]
  for start in range(144000,240000,9600):
   za=harmonic_components(a,250,48000,start_frame=start,stop_frame=start+9600,max_harmonics=3,channel=0)
   zb=harmonic_components(b,250,48000,start_frame=start,stop_frame=start+9600,max_harmonics=3,channel=0)
   phases.append(np.angle(za/zb))
  phases=np.array(phases);dev=np.angle(np.exp(1j*(phases-phases[0])))
  drift.append({'id':x['id'],'role':x['role'],'control':x['control'],'H2_max_phase_departure_from_first_window_rad':float(max(abs(dev[:,1]))),'H3_max_phase_departure_from_first_window_rad':float(max(abs(dev[:,2]))),'phase_rad_by_window':phases.tolist(),'first_frame':144000,'window_frames':9600,'windows':10})
 stationarity={'scope':'Post-capture explanatory analysis on unchanged raw audio; not a new predeclared acceptance rule. Ten consecutive50cycle windows over3..5s. No fit.','rows':drift}
 write_json(OUT/'stationarity.json',stationarity);write_json(DEST/'agent001-stationarity.json',stationarity)
 refgap=[x for x in r['contrasts'] if x['kind']=='gap' and x['role']=='reference' and x['control']=='B088']
 lines=['# F500 agent001: retained phase after incommensurate gaps','',
 'The measurements support a retained, waveform-conditioned phase state. They do not identify a unique clock equation or justify scaling the synthesis-mark rate by the formant ratio. A new architecture should estimate waveform frequency/intervals while preserving a coupled latent grain/window phase across voiced history and dropouts; it should reproduce unchanged fundamental phase and approximately harmonic-order-minus-one phase changes. This is a research direction, not a vendor-law or fidelity claim.','',
 'All F100–F400 material is development. No new F500 reserved manifest, source, or audio was accessed. Only the installed, normally licensed Little AlterBoy VST3 audio interface and exact frozen native controls were used. No protected implementation, decryption, unpacking, licensing hooks, patches, or debugger was used.','',
 '## Existing F400 audio first','',
 'All 52 reference/B088 harmonic projections from the 26 original F400 pairs recomputed exactly from retained audio. Four old gap lengths were 20/40/80/160 ms: every inferred clock-frequency slope is exactly aliased modulo 50 Hz. The principal H2 slopes −1.050786 Hz at Formant −3 and −1.112908 Hz at +3 have descriptive mean absolute phase errors 0.005685/0.007459 rad, but this never identified a 1 Hz internal drift.','',
 'With the declared single-latent-phase convention Δφ_h = 2π(h−1)νg, all fixed ν = ±fr, ±f/r, ±f(r−1), ±f(1−1/r), r=2^(F/12), f=250 Hz, give H2 mean absolute circular error at least 0.751665 rad on the old board. Zero phase scores 0.492149/0.519841 rad. H3−2H2 mean absolute errors 0.067205/0.035519 rad favor a shared latent phase without identifying its rate.','',
 '## Declared acquisition and controls','',
 'The frozen policy preceded every new audio call. Exactly 32 new reference/native pairs and four explicit repeat pairs completed once. The board uses baseline and gaps of 1111/2765/4983 frames (23.145833/57.604167/103.812500 ms) at Formant ±3 with all three native controls; 125/500 Hz conditioning is measured with B088 at both signs and S003/R067 at +3. The gap-frame gcd is one, so this finite grid removes the old 50 Hz exact alias and retains a 48 kHz sample-grid alias.','',
 'Every capture is fresh-process/instance, 48 kHz/block128, Pitch0, Drive0, Mix100%, Linkoff, Transpose, Output0, bypassoff. Input is a −30 dBFS-peak 250 Hz stereo sine, 250 ms preroll, 5 s active, 750 ms tail, and 384-frame endpoint ramps. The change begins at2.25 s after2 s voiced conditioning. Frequency history crossfades for100 ms into the common carrier. Complete raw outputs remain local. The explanatory projection spans3..5 s, exactly500 carrier cycles. No normalization, gain, phase, polarity, waveform alignment, or delay fitting occurs. Full raw metrics are retained.','',
 'All105 installed reference files remain byte-identical to the F400 seal; readable CFBundleVersion is5.5.4.18982. Exact frozen control binaries and every sealed control source hash were checked before and after capture:','',
 '| Control | SHA-256 |','|---|---|']
 for name,v in c['controls'].items():lines.append(f"| {name} | `{v['binary_sha256']}` |")
 lines+=['','## Gap and history results','','| Gap frames | F | Reference H1 phase rad | Reference H2 phase rad | Reference H3 phase rad | Reference suffix residual dBFS |','|---|---:|---:|---:|---:|---:|']
 for x in refgap:lines.append(f"| {x['value']} | {x['formant']:+} | {x['phase_rad'][0]:.6f} | {x['phase_rad'][1]:.6f} | {x['phase_rad'][2]:.6f} | {x['late_residual_rms_dbfs']:.3f} |")
 lines+=['',
 'Each compared3..5 s input suffix is sample-byte identical. Reference H1 stays within0.003142 rad; H3−2H2 mean absolute error is0.055553/0.024316 rad at F−3/+3. The previously descriptive low-frequency branches predict new H2 contrasts with0.197296/0.206254 rad error, versus0.840879/0.837650 rad for the best competing old50 Hz alias among k=−10..10. Thus these probes favor the low branch within that declared alias family.','',
 'The low branch is still not an exact law: the shortest gap rotates H2 positively. An unrestricted declared−500..500 Hz descriptive phase grid finds432.440/432.379 Hz with errors0.184648/0.192954 rad, only slightly lower than the frozen low-branch predictions and among many near-minima. All local minima are retained. The best fixed ratio law still scores0.601581/0.590539 rad, worse than the zero prediction0.435825/0.456336 rad. Pairwise gap-increment scores are also retained and do not rescue the fixed ratio laws. There is no justified unique oscillator frequency.','',
 'B088 and S003 converge to their baselines: gap H2 contrasts are at most1.36e−6 rad and late residuals about−135..−152 dBFS. R067 retains phase, but with the wrong trend: gap H2 is0.106127/0.091443/0.052534 rad at−3 and0.136486/0.118309/0.069073 rad at+3. Retention alone does not reproduce the reference.','',
 'The reused125/500 Hz development recipes reproduce the prior reference H2 histories exactly:0.877393/−1.666535 rad at−3 and0.894450/−1.742118 rad at+3. At+3, R067 gives−0.793721/−0.922904 rad; S003/B088 converge near zero. This discriminates frequency-history response from a generic persistent-clock label.','',
 '## Competing explanations and architecture limits','',
 'Irregular gaps end at different carrier phases and discontinuities. Dropout entry/exit, waveform frequency or interval estimation, voicing confidence, and phase correction can therefore contribute to persistent phase. The three gap lengths cannot separate those contributions. Harmonic mixtures can depart from a pure single-clock law. Reliable phase requires−80 dBFS and within60 dB of the strongest harmonic; weak H4..H8 remain recorded without inference.','',
 'A useful next architecture is a waveform-derived frequency/interval observer that updates a retained coupled synthesis phase, with explicit voiced confidence and dropout evolution. Keep marks and source/window geometry consistent with pitch preservation; formant ratio changes grain read slope, not a presupposed ratio-scaled emission clock. A source-anchor-only delay rotates H1 and conflicts with this board. Peak reanchoring erases history as in S003/B088, while an open-loop persistent clock can retain the wrong history as in R067. Neither existing class resolves the measured constraints.','',
 '## Integrity and failures','',
 f"All{len(r['technical_reference_repeat_checks'])} duplicate-reference comparisons and all four explicit reference/native repeats are sample-byte equal. Every readback and manifest verifies. A second independent audio read reproduced all72 reference/native harmonic arrays exactly. All full captures, unfitted metrics, controls, phase errors, minima, and code remain local; scalar evidence and code snapshots are retained here. No listening, natural-material fidelity, hardware, installation, or release claim follows.",'',
 'One metadata-only preflight asserted the short-version string without its authorization suffix; it failed before declaration or audio and was corrected to use CFBundleVersion plus105 exact hashes. One analysis-only NumPy/list aggregation error was corrected after preserving the failed script and failure record. The unchanged32+4 audio campaign had no capture retry, timeout, or failure.','']
 (DEST/'agent001-report.md').write_text('\n'.join(lines))
 code=DEST/'reproduction'/'agent001';code.mkdir(parents=True,exist_ok=True)
 for name in ('probe.py','analyze_f400.py','analyze_new.py','analyze_new-v1-failed.py','finish.py','preflight-failure.json','analysis-failure.json'):
  shutil.copyfile(OUT/name,code/name)
 write_json(DEST/'agent001-code-index.json',{'code':{name:sha256(code/name) for name in ('probe.py','analyze_f400.py','analyze_new.py','analyze_new-v1-failed.py','finish.py','preflight-failure.json','analysis-failure.json')},'capture_config_sha256':sha256(OUT/'config.json'),'capture_report_sha256':sha256(OUT/'report.json'),'stationarity_scope':stationarity['scope'],'capture_complete':json.loads((OUT/'capture-complete.json').read_text()),'new_F500_reserved_access':False})
 print(json.dumps({'report':str(DEST/'agent001-report.md'),'stationarity_max_ref_H2_rad':max(x['H2_max_phase_departure_from_first_window_rad'] for x in drift if x['role']=='reference'),'stationarity_max_ref_H3_rad':max(x['H3_max_phase_departure_from_first_window_rad'] for x in drift if x['role']=='reference'),'snapshots':str(code)},indent=2))

if __name__=='__main__':main()
