# P100: isolated controls, intended behavior and reference features

Proposal by agent001, before any new audio capture or analysis. This is a new
objective, not a revision of F100–F500 criteria or results. The user explicitly
does not require bit-exact output. Proposed screening budgets below are
engineering targets, not a perceptual-equivalence theorem. Root must adopt the
matrix/measurement version before capture; any change must be versioned.

## Scope and source of expectations

VoxShift exposes eleven parameters: eight sonic controls (Output, Pitch,
Formant, Link, Mode, Drive, Mix, Bypass), two nonautomatable output meters and a
nonautomatable Preset selector. The meters and presets need functional/state
checks, not invented Little AlterBoy counterparts. `automatable=false` does
not by itself make a VST parameter write-protected.

The existing normal-host mapping is Pitch/Formant in semitones, VoxShift
Drive 0..100 to Little AlterBoy Drive 0..10, Mix 0..100, Link/Bypass booleans,
and Mode 0/1/2 to Transpose/Quantize/Robot. Output -24..+12 dB has no reference
parameter. Do not send a fictional output trim to the reference.

The verified Soundtoys manual (PDF pp.4–6) specifies octave-range Pitch, linked
Pitch/Formant movement, nearest-chromatic-semitone Quantize, and Robot locked
to one octave above middle C at Pitch=0: MIDI72, 523.251131 Hz with A440.
Robot Pitch therefore requests MIDI `72+Pitch`. Mix is described as dry/wet
balance; its gain law is not specified. Measure that law instead of assuming
linear or equal-power behavior. Decapitator lineage is not an identified DSP
algorithm or an instruction to inspect protected code.

Normal licensed hosting, readable bundle/control metadata and public sources
are sufficient here. Do not inspect or circumvent licensing, encryption,
protected implementation text or cryptographic protections. No vendor binary,
private recording identity, audio, listening assignment or key enters Git.

## Canonical capture contract

Use the published DSP Lab pin `63643e8aa908042e96864ad5cbc1815e4a34211c` for shared
transport, audio validation, signals, metrics, provenance, workspaces and
listening infrastructure. Keep fixture equations, controls, thresholds and
interpretation in VoxShift. Do not create a parallel generic host/framework.

Primary acquisition is 48 kHz, block128, fresh process/instance, program0,
all eight sonic controls explicit before mains-on. Defaults are Output0,
Pitch0, Formant0, Link off, Transpose, Drive0, Mix100, Bypass off. Preserve
250 ms preroll, the complete source body and one-second tail. Retain physical
and normalized readbacks, control order/history, reported latency and measured
impulse delay separately. No output normalization, discarded warmup, per-case
delay/gain/polarity fitting or source-dependent case exclusion.

For new static cases, force Link off first; apply Mode, Pitch, Formant, Drive,
Mix, Output and Bypass; apply the requested Link state last; then read back all
controls. If coupling changes the requested physical state, retain it and mark
the intended state unavailable rather than silently restoring/clobbering it.
This is a versioned order, not a claim that the historical adapter used it.
Separate Link-history diagnostics start neutral, enable Link, edit Pitch, and
read back both Pitch and Formant after every step; do not mix those histories
into the static-case labels.

One neutral impulse offset per processor supplies the fixed feature-time view
for all settings. Four declared impulse contexts (neutral; Pitch+7/Mix0;
audible-context Bypass on; Pitch+7/Mix100) additionally expose path-dependent
delay. Those are observations/functional calibrations, not permission to fit
an independent best alignment for every case. Raw timing is always retained.

## Fixed sonic matrix

Only the named control varies within each context. The audible context is
Pitch+7, Formant-3, Drive25, Mix60, Output0, Link off, Transpose, Bypass off.

| Family | Values of the varied control | Fixed context | Synthetic profiles |
| --- | --- | --- | --- |
| Pitch | -12,-9,-6,-3,0,+3,+6,+9,+12 st | Defaults | H125,H250 |
| Formant | Same nine semitone values | Defaults | H125,H250 |
| Drive | 0,5,10,25,50,75,100% | Defaults | H125,D220 |
| Mix | 0,10,25,50,75,90,100% | Pitch+7 | H125,H250 |
| Link | Off,on in each fixed Pitch -7,0,+7 context | Formant0, other defaults | H125,H250 |
| Mode | Transpose,Quantize,Robot in fixed Pitch0 and +7 contexts | Other defaults | H125,CSTEP |
| Bypass | Off,on in neutral and audible contexts | Context otherwise unchanged | H125,BURST |
| Output | -24,-12,-6,0,+6,+12 dB | Audible context | H125,H250 |

There are **54 tagged states, 46 unique control vectors**. Synthetic applicability
gives **108 tagged rows / 97 distinct native captures**. For each of two fixed
development vocals use these 22 tagged anchors: Pitch endpoints; Formant
endpoints; Drive 0/50/100; Mix 0/50/100; Link off/on at Pitch -7/+7; all three
modes at Pitch0; audible-context Bypass off/on; Output -24/0/+12. These are
19 distinct states per vocal. Thus the full baseline has **135 distinct native
sonic outputs**. Shared exact-case aliases must be declared, verified and
refer to one physical capture, not copied WAVs presented as fresh repeats.

Reference Output is always unity. The five nonzero Output values on each H
profile and the two nonzero vocal anchors need only native gain verification;
their reference endpoint is the one unchanged audible-context unity capture.
The baseline therefore needs **121 distinct licensed reference sonic outputs**,
not 135 independent reference settings. Output has zero reference-parameter
ranking weight. Add four impulse contexts and one silence capture per processor.
Explicit repeat diagnostics are fresh captures, never fulfilled by cache aliases.

Broad workers may evaluate only their predeclared family plus shared neutral,
silence and protected-family sentinel cases. Integrated finalists must run the
entire matrix; a domain improvement does not prove all controls match.

## Public synthetic profiles and natural material

- H125/H250: two-second harmonic sources at 125/250 Hz, known magnitude
  envelope `E(f)=.03*exp(-f/9000)+exp(-.5*((f-800)/180)^2)
  +.7*exp(-.5*((f-1600)/240)^2)+.5*exp(-.5*((f-3200)/360)^2)`;
  harmonics through 0.45*sample_rate, fixed cosine phases, -18 dBFS body RMS
  before 10 ms edge fades. Reuse the existing recipe's equations through shared
  signal primitives; give this shorter body its own P100 profile identity.
- D220: a phase-continuous 220 Hz sine, three one-second plateaus at peak
  amplitudes -30/-18/-6 dBFS, 5 ms level transitions. Drive is the only control
  changed between captures. Report each plateau and transitions separately.
- CSTEP: continuous phase, six half-second MIDI plateaus
  56.65,57.35,57.45,57.55,60.20,64.65; -18 dBFS body RMS and the same known H
  envelope at each instantaneous harmonic frequency. The two sides of the
  half-semitone boundary are deliberate; no exact rounding ties are used.
  Evaluate steady pitch on each plateau's final 200 ms and report full onset/
  transition observations separately. Do not infer transition speed from those
  late windows alone.
- BURST: the H125 waveform in [0,.4], [.7,1.1], [1.4,1.8] seconds of a two-second
  body, with 5 ms edge fades. Keep the silent intervals and complete tail.
- ZERO: two-second all-zero body with the normal preroll/tail.
- IMPULSE: one-second recording, impulse at frame12000 with amplitudes
  +.25/-.125. Use the declared path contexts above.

Natural inputs are two fixed clean monophonic development excerpts of two
seconds, selected independently of target/candidate outcomes. Keep original
levels, silence and channel policy, with explicit resampling only. Natural
selection/provenance belongs to the reservation owner; this proposal contains
no private identities. All F100–F500 material is development. Final verification
uses separately reserved material after exact native/source/criteria freeze.
Short glides, higher-rate/block tests and automation are selected diagnostics,
not silently substituted core inputs.

## Measurements and screening budgets

Every row retains finite/shape/rate/readback checks, peak/RMS/DC per channel,
unit-full-scale exceedances, startup/onset/tail measures and raw/fixed-time
feature views. Floating values above1 indicate headroom use, not proof of hard
clipping. Output+12 is allowed to exceed unity; do not flatten it to pass a gate.
Do not add synthetic input-independent startup noise to imitate reference
initialization transients. Candidate silence should have peak <=1e-5 linear
amplitude; report the reference's own startup separately rather than copy it.

The primary ranking is a **per-control feature vector**, not waveform residual
or a pooled sum of unlike units. Use equal input weights within each family,
retain mean/median/worst and all regressions, and compare integrated candidates
on each family separately. No parameter may disappear into an aggregate mean.

| Property | Intended behavior check | Proposed reference-feature screening target |
| --- | --- | --- |
| Pitch | `f_out=f_in*2^(Pitch/12)`; <=20 cents on resolvable stationary probes | Median <=10 cents and 95th <=35 cents from reference on jointly interpretable voiced regions; coverage/missing regions retained |
| Formant | Envelope moves with `F=2^(Formant/12)`, endpoints0.5/2; Pitch0 excitation spread <=10 cents | Resolvable displacement within1 st; broad spectral shape and absolute level reported separately |
| Quantize | Nearest A440 chromatic note, then Pitch offset; <=20 cents in each late plateau | Correct note sequence; median pitch delta <=10 cents; settle-time delta <=50 ms when measurable |
| Robot | MIDI `72+Pitch`, independent of source plateau; <=20 cents | Same stable note, pitch delta <=10 cents; report acquisition/voicing gaps |
| Drive | Nonlinear gain/harmonic change across input levels; finite output | Plateau RMS delta <=1.5 dB; RMS H2..H8 level error <=3 dB for measurable harmonics, with extra/spurious energy separately retained |
| Mix | 0% dry,100% wet; intermediate law measured from fixed endpoint signals | Dry/wet coefficient differences <=0.03 each; endpoint-mixture residual <=-35 dB relative to output if the endpoint basis is well-conditioned |
| Link | At Pitch0, null effect; at Pitch±7, observe coupled envelope while excitation remains at requested Pitch | Coupled envelope displacement delta <=1 st where measurable; state/readback histories must agree in meaning |
| Bypass | Preserve source spectrum/level with the observed bypass delay | Gain delta <=0.1 dB; report spectral and timing departures, no bitwise reference condition |
| Output | Own-output RMS ratio follows `10^(dB/20)` within0.05 dB against Output0 | Analytic VoxShift-only check; no fictional reference control |

These targets guide screening, not a forced universal binary verdict. A row
that cannot resolve its fundamental/envelope is **inconclusive**, not a silent
pass or proof of broken DSP. A measured high-confidence deviation remains a
deviation. Reference behavior that departs from the advertised ideal must be
shown alongside both expectations rather than silently changing either.

For spectrum shape, use fixed declared log-frequency bands with the existing
shared band-energy API, and retain both absolute band levels and an explicitly
separate shape-only level-centered descriptor. A useful initial closeness target
is <=3 dB RMS active-band shape difference and <=1.5 dB overall level delta.
All frequencies/bands and activity floors must be fixed in the adapter before
capture; include candidate-only excess energy, not only reference-strong bands.
No frequency-wise or per-case waveform gain correction may be hidden in a score.

The old adjacent-harmonic envelope loss has nine ideal confidence failures in
its 50-row scope. Do not re-use that confidence flag as a blanket working
verdict. For the named H fixture a new, explicit shape descriptor may compare
harmonic dB levels to `E(f/F)` on the actual frequency grid while profiling out
one common dB offset **only inside the shape diagnostic**. Preserve that offset,
absolute levels and every shift loss; calibrate it on ideal known shifts before
target/candidate capture. Unresolved shift width or sparse spectra remain so.

Pitch analysis must retain unconstrained 30..2200 Hz YIN alternatives, broad
spectral peaks and independent periodicity evidence. A stronger second/third
partial is not automatically a doubled/tripled fundamental. No candidate may be
selected merely because it is nearest the expected frequency. Use harmonic-
family/odd-line witnesses and symmetric competing-period diagnostics when
needed; perceived pitch still requires listening.

Mix endpoint coefficients are a declared two-basis system-identification
diagnostic, not fitted gains applied to the audio or generic waveform score.
Record basis conditioning and the unfitted raw outputs. If endpoints cannot
separate the two components, the intermediate-law result is inconclusive.

## Remaining three parameters and engineering checks

Reserve **22 native auxiliary captures**: seven Preset selections and seven
manual eight-control equivalents; four meter cases (no writes, L0/R1,
L1/R0, L.5/R.5 with identical fixed asymmetric input); and four state/control
cases (edited-preset roundtrip, host-program/selector synchronization, reset,
and valid-control boundary/malformed-state recovery). Each retains its output
and config rather than only a hash. No LAB counterpart or sonic-parity score
is invented for these parameters.

Preset/program identity and all eight restored edits must agree. Meter writes
must not affect the audio; compare fixed-input native outputs within1e-7 peak
difference as an own-engine binding check. Meter values should match the source
formula's channelwise peak/release and log mapping within1e-3 normalized units
at declared publish frames. Nonautomatable flags and 30 Hz notifications are
metadata/timing observations, not sonic controls. Invalid/malformed inputs must
not create nonfinite audio; retain safety failures independently of fidelity.

## Retention, storage and final claims

The sonic baseline is 135 native +121 reference outputs, plus five calibration/
silence captures per processor and 22 auxiliary native outputs: **288 retained
outputs** (with a small number of shared input WAVs). At the declared durations
this is approximately0.4 GiB, conservatively below0.5 GiB. Up to three complete
finalist native matrices add about0.5 GiB when reference files are verified
aliases, not duplicate copies. Reserved validation, targeted engineering and
blind sessions should keep new persistent artifacts below2.5 GiB, leaving
headroom inside the root's3 GiB task budget. The adapter must calculate actual
planned bytes before acquisition and stop before free space falls below1 GiB.

Retain all baseline, selected diagnostics, finalist functional/fresh outputs and
listening audio. Broad development audio alone may be prospectively disposable:
every successful case must receive independent second WAV read/metric
recomputation, finite/length/readback/hash verification before shared DSP Lab
workspace cleanup. Preserve the complete partial workspace on any failure.
Keep compact scalar/provenance evidence, not duplicated full analyzer curves.
A digest is not retained raw audio; explicitly report disposal/missing data.
Do not delete earlier evidence or user files to create room.

Use fresh directories, retain failed attempts and do not silently overwrite,
retry, retune, reselect or relax criteria after reserved access. Freeze exact
native sources/binaries, compiler, host/adapters, runtime, fixtures and rules
before independently attested held-out access. Qualify scope per parameter.
An integrated plugin must preserve the other controls and pass its full matrix,
not merely its changed family. Prepare blind real-vocal comparisons using the
shared listening mechanism; without actual responses there is no listening or
sonic-identity verdict. Report improvements and remaining gaps candidly, with
no automatic installation, main merge or publication.

This proposal performed no hosting, signal capture, audio measurement, binary
implementation inspection or modification of historical files/environments.
