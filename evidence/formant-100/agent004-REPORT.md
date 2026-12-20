# Exploratory neutral coloration model

No implementation/default/MPC edits. No sonic-identity claim. Vocal1 was not accessed.

Compact test hypothesis: `u=F*x; y=z0 + 0.9648510192601224*u + 0.24084195433059702*D1Hz(u²)`. `F` has fixed2408sample delay,25real FIR taps and DC blocker pole0.9950680977800199 (37.770Hz). Full precision taps, complex harmonics, input/model hashes and provenance are in summary.json and postfilter-report.json. Startup is the separately measured agent005 zero trace, not a recovered generative state.

All four250Hz levels were fitted jointly on t1..3s with equal relativelevel weights. Only filter coefficients use agent005 independent signed-small-impulse data. Vocal0 and existing frozen noiseburst were evaluated after fit. All results below are exploratory.

|Input dBFS|Steady residual dBFS|Steady SNR dB|H2 amplitude error dB|H2 phase error rad|
|---:|---:|---:|---:|---:|
|-30|-75.207|39.496|-2.277|0.029|
|-18|-62.820|39.111|-2.124|0.029|
|-12|-55.656|37.963|-1.759|-0.007|
|-6|-48.152|36.415|0.639|-0.094|

|Validation|Archived raw SNR|Archived fixed-delay SNR|Model measured-delay raw SNR|Model residual dBFS|
|---|---:|---:|---:|---:|
|noise-burst|-4.761|0.237|28.395|-57.335|
|vocal0|-5.976|8.143|39.057|-65.399|

Model raw includes its measured fixed delay, so model fixed offset=0; original VoxShift fixed offset=-371 is preserved verbatim. Full-capture startup/tails remain. Toneonly delayed polynomial failed broadband noise despite strong toneSNR; fixed coloration filter is necessary. The full measuredFIR quadratic hypothesis scored26.91dB noise/35.70dB vocal0; compact postfilter quadratic scored28.40/39.06dB. These topologies are not equivalent and no promotion is justified. Higher order fits are retained in all reports;degree5 improves some errors but has unvalidated extrapolation.

H2 still misses lowlevel amplitude by several dB, and phase and H3 residuals remain. TotalSNR is dominated by H1. Do not interpret these scalar gains as identity.

Next tests:
1. Freeze compact quadratic coefficients,startup policy,latency before any new captures.
2. Acquire independent normallylicensed neutral tones125/250/500/2000Hz at -36/-24/-12/-6dBFS with0/pi2 onset phases; report complexH1..H5 and raw/fixed fullcapture residuals without fitted gain/delay.
3. Fit generative startup/DCstate using repeated zero captures at48k128 only; verify same state predicts untouched existing noise/vocal0 tails, then hold fresh material for final test.
4. Use a predeclared leave-one-level-out250Hz fitting study; specifically test whether H2coefficient is level dependent or needs one dynamic asymmetric branch.
5. Compare F->quadratic versus quadratic->F and parallel quadratic FIR on fresh independent noise and vocal; do not choose topology solely on totalSNR; report complexharmonic residuals.
6. Repeat frozen coefficient model at44.1/96kHz and blocks32/512 only after declaring rate-scaling of FIR/DCpole; do not silently reuse48k taps.
