# F500 TD-PSOLA research results

**No finalist qualifies on the unchanged fresh reference-fidelity criteria.**
T045, T040 and T077 reduce the mixed mean against B088, but each worsens the
mean spectral component and breaches individual-case guards. Strict native
invalid-control, malformed-state and stereo-independence gates also fail.
The full functional verdict is false. B088 remains the research incumbent;
the released original/default remains production. These experimental native
binaries have not been installed, released or qualified for MPC hardware.

## Fresh reference fidelity

One normally licensed Little AlterBoy 5.5.4.18982 VST3 campaign supplies all
six processors: original, B088, secondary S003 and the three exact finalists.
The source/build/runtime/adapter/protocol seal preceded new reserved access.
There was one capture attempt and one validation attempt, with no retry,
retuning, reselection, exclusion, normalization or fitted gain, phase or delay.

| Finalist and pre-access selection role | Mean residual delta vs B088, dB | Mean spectral delta vs B088, dB | Mixed mean vs B088, dB | Component guard breaches vs B088 / original | Qualifies |
| --- | ---: | ---: | ---: | ---: | --- |
| T045 — lowest development primary | -1.069314254 | +0.154069924 | -0.457622 | 9 / 7 | No |
| T040 — lowest development worst component | -0.807186666 | +0.279319416 | -0.263934 | 9 / 11 | No |
| T077 — additional phase subset alternative | -0.968866971 | +0.178677036 | -0.395095 | 9 / 6 | No |

Lower deltas improve numerical reference error. The mixed mean is the arithmetic
mean of residual-RMS dBFS and spectral-magnitude-RMSE dB deltas; it is not a
perceptual distance. All three improve both mean components against original,
but all three breach its individual-case guard too. The full anonymous
[public scalar report](../../evidence/formant-500/agent096-execution-status.json)
retains absolute values, both raw and fixed-delay views, component means and
medians, groups, all regressions, neutral/synthetic cases and S003 results.

Qualification still requires both mean components strictly below zero against
**both original and B088**, and every individual natural shifted component at
or below +1.0 dB against each comparator. The primary set is six natural inputs
at six nonzero formants: 36 cases. Neutral and synthetic rows have zero primary
weight. S003 is secondary, with zero qualification and tie-breaking weight.
An improved mixed mean cannot replace either component or the case guards.

All 342 native renders and 57 unique reference renders completed, including
calibrations: six processors × (56 cases + one calibration). All 738 WAVs remain
local. The same original reference archive supplies B088, S003 and every
finalist, and its copies were checked unchanged. Full startup, 250 ms silence
preroll and one-second tails remain in the measurements. Each processor uses
one independently measured neutral offset across all settings; reported and
measured delay remain separate. Every case receives finite stereo float32,
length/hash, control/readback, timing/reset/latency and exact metric readback.

The fresh scope is six natural stems from six song groups, with four conservative
collection groups and two linked pairs. Six independent singers, sessions or
library origins are not established. All F100–F400 material is development.
Numerical results do not establish sonic identity or perceptual equivalence.

## Development and phase selection

All 80 native TD-PSOLA configurations T005–T084 completed the frozen four-suite
development matrix: 16,800 comparisons, including 10,560 primary comparisons.
Every configuration has a negative mixed primary mean against B088; 19 improve
both component means. The best primary mean is T045 at -0.483645004 dB.
The independent [development reconstruction](../../evidence/formant-500/agent091-report.md)
reproduced all 80 retained scalar results and checked 91,779 distinct file
identities. Its [full report](../../evidence/formant-500/agent091-report.json)
retains all model rankings, component tradeoffs and regressions.

The primary score weights 22 natural inputs equally and their six nonzero
formants equally, giving 132 cases per model. It uses the fixed neutral offset
and the same two-component mixed arithmetic as above. T040 minimizes the
largest natural shifted component regression across both original and B088;
its positive development mean spectral delta remains visible.

Before candidate phase capture, the union of the lowest-primary eight and
lowest-worst eight was fixed at 16 models. Each completed 12 diagnostic
captures once: 192 recordings and 320 reliable H2/H3 condition-minus-baseline
contrasts, with no failed capture or retry. The fixed board uses baseline,
three gaps and 125/500 Hz conditioning at Formant -3/+3. The coherent projection
region is frames 144000..240000 at 250 Hz, channel 0. Every required harmonic
must meet the existing -80 dBFS and 60 dB relative reliability limits.

T077 has the lowest mean absolute wrapped phase-contrast error within that
subset, 1.568673743 rad, and both development mean components improve against
B088. This fills the third, distinct alternative slot. **All 16 phase MAEs are
worse than B088's 1.139033056 rad**, and 212 of 320 individual contrast errors
regress. Phase has zero primary weight; this choice establishes no phase
superiority. See the complete [diagnostic report](../../evidence/formant-500/agent092-report.md)
and independent [selection](../../evidence/formant-500/agent091-selection.json).

## Actual native scope and adverse functional findings

The generated C++ engine implements separate persistent analysis and synthesis
clocks on the voiced Transpose/Link-off path. Pitch sets synthesis-grain spacing
with `P=2^(Pitch/12)`; Formant sets within-grain source resampling with
`F=2^(Formant/12)`. The source cursor advances one sample per output sample at
`n-2048` internal source time. Formant -12/0/+12 therefore means 0.5×/1×/2×.
Fresh compiled endpoint mapping was exact; moved, settled mapping was within
1.2e-7, and actual source-read slope followed F independently of Pitch.
The internal 2048-frame source offset is not the end-to-end latency: fresh
finalist/reference captures report 2417 frames and measure a 2419-frame neutral
impulse peak delay. Both are retained without replacing one with the other.

This was exercised by 82 native preflight builds/544 cases, 140 independent
audit cases, 40 dirty-reset cases and 420 sample-exact S003/B088 development
controls. Those scoped successes do not override the final native failures.
Quantize, Robot and Link-on use the inherited STFT path. Acquisition/unvoiced
fallback and zero extension remain; `F>2P` can leave grain-support holes.
High-rate guards can disable the grain path. Fidelity conclusions are at
48 kHz/block 128; finite high-rate output is not high-rate fidelity qualification.

The ordinary finalist matrix retains 228 output WAVs plus four input WAVs:
75 two-knob rows and calibration per finalist. Each model passes 72/75 selected
global-YIN pitch checks. The selected estimate fails at Pitch -6/Formant +6 for
125, 250 and 500 Hz inputs. Alternative minima remain unresolved; these are
selected-estimate failures, not an independently established physical octave
error. Each model passes 32/50 envelope rows, with 18 confidence failures,
12/15 cross-Formant pitch groups and 2/10 cross-Pitch envelope groups.

| Engineering family | Recorded native result | Material scope limit |
| --- | --- | --- |
| Neutral/dry/bypass | 319/322 checks pass | Three unequal-hash bypass bounds lack historical waveform samples; the missing distance is not an observed DSP error |
| ABI/state | State and unknown-ID compatibility pass | Strict invalid-control and malformed-state safety fail, 26 cases per finalist |
| Stereo | Routing passes | Strict independence fails at all four tested nonzero formants per finalist |
| Reset | All 32 new cases per finalist pass | Historical original baseline remains only 2/32 complete |
| Rate/block | All 480 renders pass finite/repeat/chunk/latency checks | CPU/wall/RSS are observations without a resource pass budget |
| Levels/onset/tails | All 300 captures pass the declared gate | Limited to the frozen recipes and bounds |

The [engineering terminal summary](../../evidence/formant-500/agent093-engineering-terminal-summary.json)
preserves every family verdict. The independent final audit remeasured all 225
ordinary rows and retained observational outputs exactly. Each finalist's
75 observational static rows match the ordinary audio byte-for-byte and pass
all 75 scoped exact counter checks. Those mechanism observations do not erase
the selected-pitch, envelope or strict engineering failures.

The [terminal functional report](../../evidence/formant-500/agent093-native-functional-results.json)
records 366/366 observational captures with all input/output audio retained and
zero ordinary or historical comparator recaptures. Per finalist, all 72
nonneutral static rows demonstrate actual nonzero grain contribution; dirty
reset and all eight non-128 block comparisons are byte-exact. The 49 diagnostic
rows comprise 47 new captures and two reused static corners. All ten history
contrast rows are reliable, with no numerical phase/history verdict.

The same telemetry exposes the support limits: at Pitch -12/Formant +12,
approximately 51.9–53.3% of active grain calls lack support and minimum overlap
is zero. The recorded guarded zero-extension read fraction there is zero;
grain-support holes must not be confused with a proven memory-read failure or
with silence in the complete downstream output. At 96 kHz, each tested extreme
per finalist has 816,000 source-bound-false channel ticks and zero actual grain
calls despite voiced/ready periods: these cases run fallback only. This is not
full-range TD-PSOLA support or high-rate fidelity qualification.

**Retention deviation:** the inherited neutral, ABI, reset and rate runners
retained hashes/scalars, but no input/output WAV or F32 audio. Their output
cannot now be independently reread or remeasured. A hash is not retained audio.
Earlier preparation overstated raw retention; the
[explicit correction](../../evidence/formant-500/agent093-retention-deviation.json)
is authoritative. Ordinary, observational, stereo and levels audio remain local;
150 stereo WAV outputs and 300 level F32 outputs were independently remeasured.
The terminal retained inventory contains 1,434 available audio files, all checked
finite/stereo on a second read, and 7,171 total result artifacts. This does not
satisfy the planned all-raw-retention requirement for the four memory-only
families. No successful case was replayed to repair the missing retention.

## Audit, listening and reproducibility

The independent [final audit](../../evidence/formant-500/agent097-audit.md)
reproduces all fresh raw/fixed metrics and the empty eligible order, checks all
342 fresh case/calibration pairs, remeasures all 225 ordinary rows and retained
observational outputs, and preserves the missing-audio and historical-baseline
limits. Retained trees match before and after. Agent097 prepared the read-only
audit and completed the fresh/engineering portions; after agent097 became
unavailable, the coordinator ran its unchanged native audit and finalizer once
telemetry became terminal. This
[disclosed continuation](../../evidence/formant-500/root-independent-audit-continuation.json)
is not another agent launch. No host load, capture or rerender occurred in the
audit.

Three [blind listening sessions](../../evidence/formant-500/agent098-report.md) are
prepared and verified. Each uses the same 12 predeclared pairs (all six naturals
at Formant -12/+12), four trials per pair: 48 trials/session, 144 total. All 432
opaque WAV copies preserve full capture bytes, startup, original levels and
tails. Keys remain outside public sessions and Git. There are no listener
responses and no listening, discrimination or equivalence verdict. Preparation
does not establish statistical independence or adequate power. No resource-budget,
release or hardware qualification follows from this round.

Use the [development API](FORMANT500_API.md), [model declaration](FORMANT500_MODELS.md),
[sealed capture/validation API](FORMANT500_CAPTURE_API.md), and the new
[functional/build companion](FORMANT500_FUNCTIONAL_API.md). The frozen
[protocol](../../evidence/formant-500/PROTOCOL.md) defines the objectives and limits.
Successful broad-search scratch audio was deliberately disposed only after its
original complete second read; later audits reconstruct retained scalars and
provenance, and do not claim to rehash unavailable audio. Selected phase, fresh
and available functional audio remain local. Public reports contain anonymous
scalars/provenance, without new private source identities or audio.

All changes remain staged by user instruction: no commit, publication, dependency
pin change, push, merge or installation. DSP Lab's new YIN capability is an exact
local unpublished patch, described in the companion guide; the original frozen
capture runtime and published consumer pin remain unchanged.
