# Agent020: production envelope bandwidth and clamps

Source SHA256 verified against agent086-source-controls.json:
`0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6` (VoiceEngine.h, lines36,238–273,309).
Recorded evidence: [agent017-formant-envelope.json](agent017-formant-envelope.json), SHA256
`5f3874659ec7829d9049bc2aeacc17cc3738c60b62cb327717a959c69e581b83`. Retained measurements, no new render.

Let Δ=sr/2048 and h=voiced?trackerHz:180. The production radius is
r=clamp(floor(0.7h/Δ),4,60). Two normalized length L=2r+1 box blurs act
on linear FFT magnitudes. Away from DC/Nyquist, their exact kernel is
K[m]=(L−|m|)/L² for |m|≤2r: support span4rΔ Hz, interpolated FWHM
LΔ Hz, RMS frequency spread Δsqrt(2r(r+1)/3). These are smoothing widths,
not a physical formant bandwidth or a measured audio-filter cutoff.

|sr Hz|65Hz r/FWHM Hz|180Hz r/FWHM Hz|1000Hz r/FWHM Hz|
|---:|---:|---:|---:|
|8000|11/89.8|32/253.9|60/472.7|
|44100|4/193.8|5/236.9|32/1399.7|
|48000|4/210.9|5/257.8|29/1382.8|
|96000|4/421.9|4/421.9|14/1359.4|
|192000|4/843.8|4/843.8|7/1406.2|

The unclamped FWHM is approximately1.4h, with bin quantization. The lower
clamp holds while h<5Δ/0.7 (minimum FWHM9Δ); upper saturation begins
at h≥60Δ/0.7. At192kHz estimates below669.64Hz use r4, so their
843.75Hz width is independent of F0. At8kHz r60 starts334.82Hz: the1000Hz
row is capped at472.66Hz rather than roughly1400Hz. Smoothing therefore differs across rates.
Near DC/Nyquist each blur truncates and renormalizes independently, so the
interior triangular formula fails and boundary weighting is asymmetric.

For input bin k, P=pitch ratio, F=formant ratio, d=kP:
Aout(d)=M(k) clamp(E(d/F)/max(1e−5,E(k)),0.05,20).
Isolated Formant has P=1: bins stay at k, with E(k/F)/E(k) correction.
Pitch reassigns bins to kP using linear complex deposition and phase locking;
its envelope correction is E(kP/F)/E(k). Ignoring clamps/rebin loss, output
at frequency d approximates fine structure M(d/P)/E(d/P) times E(d/F).
With F=1 it seeks envelope preservation during pitch change; linked F=P
makes the ideal correction1. Artifacts remain distinct.

Correction is limited to ±26.0206dB; the denominator floor and clamped
sample coordinates add distinct nonlinear/boundary limits. Even isolated
Formant can hit them. At P=F=1 the explicit neutral branch copies the FFT,
so neutral transparency does not validate nonneutral envelope behavior.
Agent017 records all16 nonzero synthetic shifts with intended sign, yet
absolute band errors2.98–11.17dB: direction alone cannot qualify bandwidth.

Action: retain the working shift law; before changing tuning, use existing
or separately authorized matched-rate/F0 diagnostics to separate radius
floor/cap effects from gain-clamp and rebin effects. Do not pool these
width regimes or infer sonic identity. No audio, host, build, tests, private
manifest or runtime/source changes; source/math and retained scalar audit only.
