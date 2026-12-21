# Agent047: actual Quantize vibrato audit

The retained QVIB pair is **inconclusive for dynamic pitch agreement and snap
timing under the frozen family policy**. Fixed-neutral analysis resolves only
4/96 reference windows and 3/96 native windows, with no jointly resolved window.
This is an actual retained-audio result, not an analytic model or a proposed test.

| View | Reference supported fundamental | Native supported fundamental | Jointly resolved |
| --- | ---: | ---: | ---: |
| Raw |2/96|7/96|1/96|
| Fixed neutral time |4/96|3/96|0/96|

Fixed-neutral reference statuses are 4 supported, 52 multiple primitive families,
12 insufficient/off-grid and 28 no voiced periodicity. Native statuses are 3
supported, 37 insufficient/off-grid and 56 no voiced periodicity. The unchanged
source itself resolves 23/96, with 15 multiple-family, 1 insufficient/off-grid and 57
unvoiced windows. Missing or ambiguous observations are retained, not replaced
by a nominal note, the first YIN minimum or the largest spectral peak.

The four fixed-neutral reference observations occupy nearest notes 57 and 58
(2 each); their absolute deviations from their **own observed nearest notes**
are 2.69–3.16 cents. The three native observations occupy nearest note 58 and
deviate 1.12–14.61 cents. These sparse selected windows cannot establish whole-
contour vibrato suppression or snap accuracy. Neither processor has an adjacent
resolved-window pair in the fixed-neutral view, so a zero observed adjacent-note
change count does not imply absence of snaps. The sole raw joint observation
is native minus reference −16.76 cents; no dynamic accuracy screen is applied.

Full 156000-frame stereo RMS is 0.07264694 reference and 0.05212050 native
(native −2.884 dB). Peaks are 0.51933694 and 0.63839114, with no samples at or above
unit full scale. Both channels agree. Startup, tail, DC, every per-window level,
and every unresolved or transient window remain retained. Tail maxima include
the delayed signal and do not measure settling.

The input uses 400 phase-continuous 5 ms held notes over 2 s:
`57.5 + 0.65*sin(2*pi*5*j*0.005)`, j=0..399, with Mode 1/Pitch 0 and other controls
at the declared defaults. Every analysis window contains changing nominal MIDI.
Of 96 nominal input windows, 76 contain both untied nearest-note 57 and 58 samples;
20 contain one untied nearest note plus half-note ties. The scalar summary's 96
mixed-option count includes those ties. This nominal occupancy is an input
reference only and never selects an output family or target.

Method: 96 windows of 4096 frames, hop 960, source bounds
`[12000+960*j,16096+960*j)`, left-channel pitch and stereo levels. Raw offset is 0;
fixed-neutral offsets are 2048 native and 2419 reference, independently rechecked
from the retained neutral impulses. Host latencies remain 2048/2417 respectively.
Core YIN stays 30–2200 Hz, threshold 0.15 and RMS floor 1e−6. Existing DSP Lab YIN
alternatives and `parameter100_pitch_family.py` adjudicate each frame without an
intended-frequency witness. All 480 source/output family records are local.

The 85.333 ms windows and 20 ms hop smear transitions. They cannot establish 50 ms
settling, exact snap timing or a timing pass. The stationary 20-cent screen does
not apply to these changing frames. Reference behavior is descriptive. No sonic
identity, listening, hardware, internal-tracker or control-law verdict follows.

The analysis rechecked the exact 26-output capture report, plan, all 147 original
archive entries, source/helper digests, two independent QVIB output reads, exact
core feature recomputation and neutral impulse delays. No new capture, host,
audio fit, source/runtime change, installation, held-out access or commit.

Compact artifacts are `agent047_analyze.py`,
`agent047-quantize-vibrato-method.json`, `agent047-quantize-vibrato-scalars.json`
and this report. Method declarations preceded agent047 output pitch analysis.
Full curves are retained at the local aggregate diagnostic artifact
`/private/tmp/voxshift-p100-runs/agent047-quantize-vibrato-diagnostics.json`,
SHA256 `41bca711a42dca9d95037fd81a620a210cb6fe47da48c6ff2123a4d8e043a949`.

Reproduce from this repository using the frozen interpreter and fresh output
names (the script rejects existing result files):

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent047_analyze.py \
  --method evidence/parameter-100/agent047-quantize-vibrato-method.json \
  --output /private/tmp/agent047-reproduction-scalars.json \
  --diagnostics /private/tmp/agent047-reproduction-diagnostics.json
```
