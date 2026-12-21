# Parameter-100 native source audit

This is a source/design review of VoxShift at `a6bdc5f`, before this round's
baseline captures. It identifies implementation facts and testable proposals;
it does not establish what Little AlterBoy implements or claim that a proposed
change will sound closer. No plugin was built, hosted, installed or measured.

## Priorities

Measure the reference's Robot, Quantize and Drive behavior before investing in
another large Formant grid. Their current native laws contain substantial
assumptions. Preserve Output, dry Mix and Bypass behavior if the new direct
measurements confirm that they already satisfy their contracts. A valid
control does not need an arbitrary alternative implementation to fill an
agent allocation.

The current default engine is STFT. The `psola` option in the normal builder
is the earlier Formant-only research path, **not** the later F500 dual-clock
engine. Its activation requires Pitch approximately zero, Transpose and Link
off. F500 generated a distinct engine in research source snapshots.

## Current native behavior

Source locations refer to `plugins/VoxShift/src/VoiceEngine.h` and
`plugins/VoxShift/src/VoxShift.cpp` in this checkout.

| Control | Current source behavior | New measurement/design priority |
| --- | --- | --- |
| Pitch | At each 256-sample hop, a 10 ms one-pole updates semitones. STFT bins are remapped by `P=2^(shift/12)` with identity phase locking and fractional destination-bin distribution. The source cursor and hop rate are fixed. | Measure excitation families, fixed-Hz envelope, sidebands and onset behavior independently. Correct fundamental ratios do not establish preserved formants or similar texture. |
| Formant | A twice box-smoothed magnitude envelope is sampled at `dest/F`; the correction is divided by the source-bin envelope and clamped to 0.05..20. `F=2^(effective Formant/12)`. The core allows effective linked Formant -24..24. | Retain the requested 0.5/1/2 mapping at -12/0/+12. Test envelope direction and shift at dense harmonic spacing; report confidence and high-F0 sampling limits rather than treating every failed fit as a signal error. Examine peaks above full scale. |
| Link | Adds smoothed Pitch to the Formant target; the Formant target then passes through its own smoother. Readback values remain independent parameters. | Determine normal reference parameter-order/readback semantics first. A UI knob-coupling convention and an internal DSP offset are different contracts. Test toggles at a fixed nonzero Pitch, with explicit control order. The nested smoothing can add transient lag. |
| Quantize | When the shared tracker is voiced, it rounds the estimated input MIDI note, then adds the Pitch knob: `shift=Pitch+round(note)-note`. With unvoiced input it falls back to the Pitch knob. | Measure whether the reference rounds before or after transposition, its tuning anchor, note boundaries, hysteresis and transitions. Fractional Pitch currently detunes the rounded output; that may or may not match the reference. |
| Robot | When voiced, targets MIDI 72 plus Pitch. With unvoiced input it falls back to the Pitch knob. | Measure the reference's fixed-note intercept and Pitch-knob relationship rather than assuming C5. Test several input notes, detuned tones, glides, short notes and gaps. |
| Drive | A biased rational shaper uses `v=x*(1+24a)+0.12a`, subtracts the bias response, divides by `1+2a`, and blends by `a`. A 10 Hz DC blocker is also blended by `a`. There is no oversampling in this path. | Measure input-level/Drive-dependent gain, H2/H3 and higher harmonics, odd/even balance, recovery and alias products. Consider a calibrated input-gain/shaper/output-compensation law and an antialiased candidate only if the baseline supports it. Do not optimize away legitimate level changes with fitted gain. |
| Mix | Linear interpolation of N-sample delayed dry and processed wet, before Output. Mix=0 bypasses the wet contribution but still applies Output. | Measure endpoint interpolation and the reference mix law at fixed audible effect contexts, including 0/25/50/75/100. Neutral wet/dry alone is an insufficient Mix probe. Check phase cancellation and aligned latency without requiring sample identity to the reference. |
| Output | Converts dB to `10^(dB/20)` and smooths amplitude with a 10 ms one-pole after dry/wet interpolation. | This is a VoxShift-only control. Verify gain law, range, ramp and headroom against analytic expectations; do not invent a reference control. Preserve the correct law unless measurements identify a defect. |
| Bypass | A smoothed crossfade after Output selects the N-sample delayed dry signal. Full Bypass therefore overrides Output as well as wet processing. Internal processing continues. | Test latency, dry gain, toggle continuity and recovery in a nonneutral context. Compare actual reference bypass behavior through the normal host API. Report whether the reference bypass is plugin or host behavior. |

The parameter wrapper snapshots controls once per process block; Pitch/Formant
then update at the STFT hop. Automation timing must identify actual event/block
boundaries. `Mix`, `Drive`, Output gain and Bypass update samplewise internally.

The mode/envelope tracker receives `(L+R)/2`. Anti-phase stereo can cancel that
tracking input even when each channel contains a valid periodic signal. The
STFT channels themselves are separate, but shared tracking can affect both.
Test mono, identical stereo, opposite-polarity stereo and one-sided inputs;
reference coupling must be measured rather than assumed to be a defect.

Input samples are sanitized and limited to +/-8; the output is floating point
without a final limiter. Peaks above unity are headroom observations, not proof
of hard clipping. The generic parameter clamp does not reject NaN. Invalid
control/state handling deserves a verification task, separate from valid
audio-control similarity and from any broader SDK change.

## Include the wrapper parameters

The plugin exposes eleven parameters: eight sonic controls, two output-meter
parameters and a Preset selector. The latter three have no direct reference
sonic counterpart. Check meter polarity/rate/release and channel binding,
seven-program selection, saved edits and state restoration. Presets select
multiple core controls, so they are integration/state tests rather than
one-variable sound comparisons. Keep the original IDs, order, ranges and state
compatibility in every native candidate.

## Clean independent-clock candidate

Do not use the S003/ReferenceWet source as an unquestioned parent. Its generated
startup signal and fixed coloration are distinct from the core pitch/formant
law. A new native candidate should begin from the current source and introduce
a clearly separated, input-driven voiced path without input-independent
startup audio. Retain the original STFT as a declared acquisition/unvoiced
fallback until that transition is qualified.

The F500 support law has full width `2T/F`, while synthesis centers are spaced
about `T/P`. It necessarily leaves uncovered time when `F>2P`; the measured
roughly half-supported extreme is consistent with that geometry. Reusing that
law and only changing a tracker coefficient cannot solve the support problem.

One **unqualified proposal to implement and test** is:

```text
source cursor t = n - D                       # one source sample/output sample
analysis epochs a follow source periods T
synthesis centers s advance at P times the analysis frequency
source read q = a + F*(t-s)                   # anchor a <= s, age <= T
window half-support S >= T/P                  # at least one synthesis period
```

Keep analysis/synthesis clocks and period snapshots independent. At constant
P=1, shared crossing events preserve `a=s`; neutral F=1 should reconstruct
the delayed source within the declared implementation precision. The source
read omits the earlier arbitrary `(F-1)T`/fractional-sample phase offsets.
Test a stable-overlap window first; any overlap normalization must retain its
raw denominator, avoid division near zero, and be measured for envelope and
transient effects. Widening support may itself color the spectrum. There is no
claim that this is the reference algorithm or that finite-window spectral
quality follows from the clock equations.

For the source-period contract `sr/1000 <= T <= sr/65` and P,F in [0.5,2],
`S=T/P` implies S<=2T. Existing mark availability and the largest forward source
excursion require a conservative lookahead of at least
`max(S, max(0,F-1)*S)` plus interpolation margin. A candidate delay
`D=max(Nfft, ceil(2048*sr/48000))` has room for that static bound. This is not a
proof for arbitrary modulated tracker/period transitions: stale marks, support
coverage, denominator minima and read stencils still require native evidence.

Scale retention as well as delay. A conservative old-read horizon is
`D + T + abs(F-1)*S + stencil`; at 192 kHz its extreme exceeds the existing
16384-sample history. Choose a capacity from the declared maximum rate/minimum
tracked note and interpolation guard, not only from 48 kHz measurements.
Preserve enough analysis and synthesis epochs over that entire horizon; the
F500 512/1024 capacities are a useful starting point to re-prove, not inherited
evidence for new code.

The SDK already provides `Plugin::setLatency(int)` at
`framework/mpc_plugin.h:538`; it updates the VST delay and notifies the host.
The wrapper can report a rate-dependent D during prepare without inventing a
new host framework. Align both dry and fallback STFT wet to that same D. Do not
change FFT N alone: the current FFT bit reversal is specifically eleven bits.
At low rates, the fixed Nfft floor preserves room for the STFT fallback; at
high rates, add its required wet delay. Verify measured and reported delay,
reset, every block size and actual grain contribution, including 96 kHz.

## Candidate and harness reuse

- `comparison/candidate_host.py` owns VoxShift ABI/control semantics. Reuse it
  through `dsp_lab.hosts.render_float32`; do not create a second VST2 host.
- `comparison/run.py` already maps the seven reference controls and normalizes
  reference readbacks. Extend/combine that adapter, preserving all explicit
  control order, readback, reset and latency policies.
- `scripts/build.py` / `Builder.build_native` provide native compilation.
  The F500 runner demonstrates minimal snapshots containing only `src/` and
  `plugin.json`, source hashes, compiler provenance and integer definitions.
- `formant500_models.validate_project/load_candidate` demonstrate strict
  declared-source validation and generated-project identity. Their actual
  parent sources, declaration hashes and scoring matrix are F500-specific;
  do not pass new candidates through the old declarations or old 210-case
  isolated-formant score as if they were the same experiment.
- Use existing DSP Lab signals, audio readers, metric primitives, hashing,
  reports, workspaces and listening preparation. New reusable measurement or
  transport mechanisms belong there; parameter policy and this candidate's
  equations belong here.

With only about 5.7 GiB free, generate minimal source projects/native binaries,
not copies of skins, old evidence or complete repositories. Reuse verified
reference captures. Process broad development audio one owned workspace at a
time under the root's prospective second-read/recomputation/disposal policy;
retain baseline/finalist/failure audio. Keep compact scalars for all cases;
do not duplicate thousands of YIN/loss/PSD curve points into every model's
public report. Never delete prior-round audio. Missing disposed audio remains
unavailable for later independent reread.

## Proposed allocation

The companion `agent002-candidate-families.json` allocates the eighty middle
agent slots by domain. These are meaningful source, diagnostic, candidate and
verification tasks, not a demand for eighty arbitrary native variants. The
first four agents frame protocol, architecture, fixtures and baseline tooling;
the last sixteen perform integration, validation, listening preparation and
documentation/audit. Root should assign exact model changes only after the
fixed baseline identifies the actual gaps. Baseline-correct controls can use
their slots for independent stress/contract checks.

No production DSP, existing study, frozen runtime, plugin installation or
vendor file was changed. This review did not inspect vendor implementation,
licensing, encryption or cryptographic protections.
