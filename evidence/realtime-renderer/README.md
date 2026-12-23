# Streaming renderer evidence

R4 removes the fixed audio output rings and reports zero added buffering. It
remains experimental: natural-vocal pitch diagnostics have unresolved results,
and these measurements do not qualify universal sub-2 ms transformed response.
The [experiment guide](../../docs/REALTIME_RENDERER.md) defines the renderer and
API. The default Studio processor is unchanged.

[Final review](final-review.json) records the repository suite (218 methods,
29 explicit skips), the prospective timing-contract correction and its four
focused tests. Read-only review also found an unexercised R4 retune-failure
robustness gap; the frozen candidate remains unchanged and experimental.

| Candidate | Static Pitch/Formant settings passing | Result and limits |
| --- | --- | --- |
| [R1](R1.json) | 2/9 | Rejected: envelope model merged separate resonances; octave-up retained the original pitch grid. |
| [R2](R2.json) | 3/9 | Rejected: envelope width and interpolation-driven gain modulation prevent independent formant behavior and clean octave-up output. |
| [R3](R3.json) | 9/9 | Cycle-spectrum renderer; fixed 64-sample output stage remains. |
| [R4](R4.json) | 9/9 | Physically removes R3's three output rings and cursor; zero added fixed buffering. Broader sound quality remains unqualified. |

Static results cover the frozen `{−12, 0, +12}²` grid at 48 kHz, block 128,
using sine and harmonic diagnostics. Pitch, identifiable resonance and
source-grid-leakage thresholds are unchanged. Source-only ideal-grid calibration
excluded the lowest resonance at Pitch +12 / Formant −12 **before candidate
capture** because even its analytic target is unidentifiable by this observer.
All other calibrated resonance indices remain included. Octave-up unwanted
source-grid power is approximately −57 to −61 dBr.

## Buffering and changed-input response

R4's full output first differs at sample zero in all nine paired-input tests.
The unshifted innovation path can carry that response. It does not demonstrate
that every early sample already has the intended pitch/formant transformation.

At Pitch −12, the periodic component first differs after **125 / 90 / 112
samples** for Formant −12 / 0 / +12: **2.60 / 1.88 / 2.33 ms at 48 kHz**.
Other nonneutral periodic cases first differ at zero or one sample. The neutral
periodic stem is intentionally zero. These are raw differences above −60 dBFS;
no gain, alignment or polarity fitting was used. Unknown-note identification,
model evidence age and adaptation remain separate from fixed audio buffering.
The 2,048-point phase-table FFT does not impose a 2,048-sample audio queue.

The original R4 static freeze inherited R3's `reported_delay_target_samples=64`
and delayed-stem clock description. [R4.json](R4.json) preserves that policy,
its hash and an explicit annotation; these inherited fields do not describe
R4's measured zero-sample routes. The separate prospective R4 lifecycle policy
requires zero samples. The captured adapter/probe hashes identify the code
actually run; subsequent CLI contract corrections do not imply a rerender.

## Lifecycle, native and format checks

- [Lifecycle](R4-lifecycle.json): all eight methods pass, with 39 ordinary
  captures and a forced-allocation positive control. Neutral, Mix 0 and Bypass
  routes are exact at zero delay across 8/44.1/48/96/192 kHz. Tick/reset use no
  observed C++ new/delete allocations; the positive control detects both.
  Callback partitions 1/37/128/511, in-place processing, reset/reprepare,
  instance isolation, nonfinite sanitation, finite automation and tails pass.
- [Native and ARM](R4-native-arm.json): all nine actual native R4 outputs are
  byte-identical to R3 advanced by the **declared removed 64 samples**, over
  72,960 stereo frames per case. Controls, all 13 parameter identities,
  descriptors and idle readbacks are preserved. Actual Quantize/Robot ±12
  frequency error is at most approximately 0.034 cents. ARM32 and ARM64
  cross-builds pass; neither was executed or installed on MPC.
- [VST3](R4-vst3.json): fresh Studio and R4 builds, signatures and adapter checks
  pass. R4's actual exported VST3 matches native in 21 complete-output cases,
  including exact state replay and latency 0. Studio retains latency 2,048,
  legacy sound checks and all five original host methods, including 81 static
  cases. An initial sandbox AppKit registration abort is retained separately;
  unfinished GUI checks passed in a GUI-capable supplement. No gate was relaxed.

These checks do not establish hardware deadlines, arbitrary parallel-thread
safety, physical pad-to-output delay or listening acceptance.

## Natural-vocal witnesses and unresolved quality

[Native natural cohort](R4-natural.json) covers **90 actual renders: 10 local
vocal clips × nine settings**, with 72 cases at 44.1 kHz and 18 at 48 kHz.
Inputs total 123.62 seconds. Eight dry/isolated-tagged Splice files were copied
locally before inspection; two existing recordings remained on the Mac. No
normalization, cropping or resampling was applied. Tags do not certify monophony.

All frozen signal/host checks pass: finite output, no flagged dropout windows,
zero final tails, correct controls/latency/meters, and zero model/filter/history
failure counts. **47/90 cases exceed full scale; maximum peak is 3.76872 FS
(approximately +11.5 dBFS).** No limiter or normalization conceals this.
46,110 adjacent changes above 0.5 FS are descriptive witnesses, not a click
verdict. An earlier cohort's 90 attempts failed before plugin loading because
the control order lacked `read_all`; zero audio was processed. Its correction
provenance remains separate from the completed R4b cohort.

[Independent F0 proxy](R4-natural-F0-proxy.json) selected 449 input channel
windows (228 distinct source intervals) before reading outputs, across all ten
sources. Both channels use 120 ms windows with an 80 ms hop, RMS at least
−50 dBFS, source YIN confidence at least .95, and steady full/half-window
agreement within 20 cents. Every selected window is retained for every setting;
no output-confidence exclusion was applied.

Of 4,041 window-settings, **3,144 are voiced and 897 are inconclusive/unvoiced**.
Conditional voiced median/p95 absolute proxy error is 2.02/23.99 cents. These
conditional values must be read with the missing coverage: Pitch +12 / Formant
−12 resolves only **56/449**, all at low confidence, leaving 393 unresolved.
Pitch +12 / Formant 0 has 38 octave-sized discrepancies. Formant-stability
flags also remain. These diagnostics are not a natural pitch-quality pass;
missing-fundamental/estimator ambiguity requires further assessment.

All ten neutral outputs exactly equal their source times the SDK-readback gain
with zero alignment. A separate post-hoc neutral diagnostic identifies an
observer effect from different source/output YIN search ranges; using matching
ranges gives 449/449 estimates with maximum difference below 0.000001 cents.
The primary proxy report remains unchanged. This diagnosis does not resolve
the extreme-setting flags.

## Provenance and privacy

The JSON files contain compact scalar results, all relevant output identities,
source/dependency hashes and hashes of the full local reports. R1/R2 failures
remain intact. Dense traces, source recordings and rendered audio stay outside
Git. All 90 natural outputs remain local to the Mac (430,319,124 bytes); no
vocal audio was transferred to MPC or uploaded. No listening verdict,
unvoiced-Formant qualification, CPU claim, hardware execution or installation
is implied by this evidence.
