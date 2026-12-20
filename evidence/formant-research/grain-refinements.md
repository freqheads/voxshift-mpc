# Agent15 fractional epochs, grain span and epoch-clock study

All source variants are independent normal-I/O hypotheses. No proprietary executable code was inspected, decrypted, dumped, patched or loaded for static analysis. No held-out vocal1 was read and no new reference captures were made. The existing DSP Lab archive validation and VoxShift renderer/campaign runner supplied transport, provenance and unfitted metrics.

## Models

1. **fractional**: corrected experimental model2 plus parabolic fractional-sample waveform maxima, a70% measured epoch-interval/30% tracker-period blend, and four-point cubic source interpolation. The cubic path falls back to two-point interpolation at unavailable-history boundaries. This reduces integer epoch/read quantization without a lookup fit.
2. **wide-squared**: fractional candidate with doubled grain half-span and a squared Hann window. Multiplication by2/3 provides the ratio1 partition-unity scaling for four overlapping grains. The latency feasibility gate accounts for the longer support. This tests the read/window-span model rather than selecting arbitrary spectral equalization.
3. **free-clock**: an additional discriminating hypothesis authorized after the new startphase I/O evidence. It freezes the original energy Hann window and linear read kernel, replacing only waveform-max pitch epochs with a fractional frequency-driven clock. The initial/reseed epoch is floor(clock/period)*period; subsequent epochs increment by the tracked period independently of waveform maxima. The stale-history guard remains.

The first two variants were predeclared before execution. The third tests a newly observed input-startphase behavior and is not post-hoc coefficient tuning. Each candidate is compiled with VOXSHIFT_EXPERIMENTAL_FORMANT=2; source, binary and compile definition hashes are recorded in metrics.json and evaluation/summary.json.

## Full28-case development comparison

All cases are equally weighted. Score per case is0.5*(change in spectralRMSE dB-change in fixed-delay SNR dB) relative to the released baseline; lower is better. Neutral cases are retained. Raw full-duration and fixed neutral-delay comparisons remain intact.

| Candidate | Mean score | Mean spectral delta | Mean SNR delta | Spectral gains | SNR gains |
| --- | ---: | ---: | ---: | ---: | ---: |
|fractional|-1.768|-1.053|2.484|14/28|13/28|
|wide-squared|-1.845|-0.605|3.084|11/28|15/28|
|free-clock|-1.546|-0.982|2.109|14/28|12/28|

The previously frozen energy prototype has mean score−1.761, mean spectral delta−1.038dB and meanSNRdelta+2.484dB. Wide-squared wins this declared combined development score but worsens mean spectral error versus energy by0.433dB; it is not an across-the-board improvement. Fractional alone mainly improves negative-formant vocal spectra while slightly degrading positive-formant spectra.

Selected real-vocal0 results, in absolute dB:

| Candidate | Formant | Spectral before→after | SNR before→after |
| --- | --- | ---: | ---: |
|fractional|formant-m12|4.475→2.191|-0.165→-1.799|
|fractional|formant-m6|2.690→1.768|-4.350→4.313|
|fractional|formant-m3|2.702→1.990|2.680→2.547|
|fractional|formant-p3|4.148→2.898|-6.314→-1.388|
|fractional|formant-p6|5.529→3.828|-6.864→-2.378|
|fractional|formant-p12|9.396→4.829|-7.371→-7.005|
|wide-squared|formant-m12|4.475→3.476|-0.165→-1.765|
|wide-squared|formant-m6|2.690→2.734|-4.350→2.982|
|wide-squared|formant-m3|2.702→2.566|2.680→3.619|
|wide-squared|formant-p3|4.148→2.212|-6.314→-0.028|
|wide-squared|formant-p6|5.529→2.501|-6.864→-0.817|
|wide-squared|formant-p12|9.396→3.915|-7.371→-6.043|
|free-clock|formant-m12|4.475→3.712|-0.165→0.103|
|free-clock|formant-m6|2.690→2.554|-4.350→2.910|
|free-clock|formant-m3|2.702→2.803|2.680→2.081|
|free-clock|formant-p3|4.148→2.814|-6.314→-2.153|
|free-clock|formant-p6|5.529→3.393|-6.864→-3.812|
|free-clock|formant-p12|9.396→4.842|-7.371→-6.638|

## Epoch-clock discrimination

The new18-case tone probe uses100/250/500Hz, two input start phases and Formant−3/0/+3. Existing exact inputs and references were reused after shared archive validation. Harmonic relative phase is phi(H2)−2phi(H1), projected without fitting over t1..2s. Wrapped input-startphase0→pi/2 differences are:

| Frequency | Formant | Reference | Peak-locked energy | Free-clock |
| --- | --- | ---: | ---: | ---: |
|100|-3|-1.771|-0.000|-1.445|
|100|3|-1.348|-0.000|-1.559|
|250|-3|-1.088|-0.000|-1.515|
|250|3|-1.366|-0.000|-1.526|
|500|-3|-0.862|-0.000|-0.613|
|500|3|-1.073|0.000|-0.631|

Free-clock reproduces the direction and approximate size of the reference startphase dependence; peak-locked models are essentially invariant. This supports a frequency/clock-sensitive model family, not identification of vendor internals. Free-clock nevertheless loses the broad development objective to the previous energy model and has substantial errors.

## Limits and disposition

No candidate establishes sonic identity or merits automatic deployment. Wide-squared still worsens vocal0−12 SNR by1.600dB, and free-clock worsens synthetic vowel−12 SNR by3.243dB. Fractional and wide-squared remain waveform-peak locked and therefore cannot explain the new phase dependence. A further model could combine a frequency clock with a principled window/read-span choice, but that combination has not been built or evaluated here. All candidates remain frozen with original macros/default product path unchanged.

Artifacts:each candidate directory contains src/VoiceEngine.h, voxshift.dylib, build.log,evaluation/summary.json and source.patch. metrics.json retains all28rows per candidate and hashes. free-clock/period-phase-evaluation/summary.json retains all18period/phase pairs.
