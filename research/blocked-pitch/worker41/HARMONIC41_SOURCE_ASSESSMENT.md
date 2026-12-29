# Harmonic-assisted tracking: paused source assessment

Status: source review paused at the user's new restored-plugin crash incident.
No implementation, build, test, device query, filtering change or run occurred.
The findings below preserve the completed review; no candidate is selected.

Higher harmonics can help propose a fundamental when its first harmonic is
weak or missing. They do not guarantee that frequencies below 110 Hz can be
discarded without a loss of low-F0 support, nor do they remove a callback's
compute deadline or the renderer's independent model-history requirements.

## Separate contracts

The requested 70 Hz–15 kHz analysis-only feed, 65–1,000 Hz fundamental search
and 110 Hz confirmed-pitch processed-route threshold are different quantities.
An analysis cutoff attenuates frequency components; it does not set the lowest
fundamental inferable from their spacing. Audible stereo input, model histories
and output must remain full-band. No new audible or detector high-pass is
proposed here.

Current maintained `LowLatencyVoiceEngine.h:1215-1218` still uses 80 Hz/10 kHz;
the retained 70 Hz–15 kHz proposal is explicitly failed/unpromoted historical
research (`research/pitch-analysis-band/README.md`). Its report retains 36 versus
59 complete-stream startup wall misses and a true 109.5 Hz source misestimated
above 111 Hz, opening the 110 Hz route. A prospective trial must bind the actual
chosen source and preserve the requested analysis-only contract without
silently calling that archived proposal current or accepted.

`VoxShiftRenderer.h:99-102` keeps 65–1,000 Hz analysis support and requires a
confirmed estimate at least 110 Hz for the processed route. Below that threshold
it releases toward current-sample full-band audio; it does not reinterpret a
130 Hz second harmonic of a 65 Hz source as valid 130 Hz source truth.

## Existing opportunities and limitations

`AdaptiveVoiceTracker.h:117-122,169-179,264-305` already uses crossing intervals,
up to eight integer period multiples, waveform agreement and a full-range YIN
check. The shortest strong crossing candidate is provisional and explicitly
leaves a lower fundamental unexcluded. Candidate waveform verification uses
roughly one period of comparison plus one delayed period of real past support
(`runtime_period_hints.hpp:275-306`); high harmonic crossings do not make the
longer candidate's waveform support disappear.

Confirmation requires two stable full-range estimates, confidence at least .90
and at most 35-cent disagreement. The near-global selection scans the whole
curve and retains alternative troughs and octave ambiguity
(`AdaptiveVoiceTracker.h:253-303,329-374`). Current factory settings allow stable
YIN to prevail on crossing conflict but keep that conflict visible. This policy
does not establish octave certainty: the documented dominant-fourth fixture
retains 5,517 wrong selected frames.

A 65 Hz source can leave harmonics at 130/195 Hz above 110 Hz whose spacing
supports 65 Hz. An even-only 130/260 Hz signal can also be a 130 Hz source;
filtering away a distinguishing lower component cannot resolve that ambiguity.
Short-window frequency/spacing estimates depend on source assumptions, noise
and nonstationarity; there is no universal reliable acquisition bound obtained
merely by tracking a faster harmonic.

At 44.1 kHz the selected blocked tracker uses W704, lags45–678, interpolation
lag679 and 1,383 required history samples (31.3605 ms). It publishes at readiness
then every29 samples; two stable publications require additional evidence.
These are this implementation's analysis-support requirements, not a universal
theoretical limit or an audio queue. One 110 Hz period is 9.0909 ms, one 70 Hz
period 14.2857 ms and one 65 Hz period 15.3846 ms. The fixed128-frame callback
has a separate 2.902494331 ms execution period. Cold acquisition, evidence age,
transformed response, model support, queued audio and execution must be reported
separately.

`BlockedRollingYin8` commits differences for every lag every8 source samples and
forms cumulative-normalized differences through lag679 at each estimate.
`AdaptiveVoiceTracker` then searches that complete curve. A narrowed selector
alone does not remove all-lag update/normalization cost or cold history. CMNDF
at a long lag needs the short-lag cumulative prefix. Suspending long-lag state
would require a separately bounded current-epoch reconstruction before honest
full-range fallback; stale sums or a large unbudgeted replay are not fallback.
No dynamic lag-narrowing API was found in the inspected current trackers.

## Bounded ablation proposal, unimplemented

First freeze an exact source/analysis feed and preserve all current full-range
statistics, publications, confirmation, audio and ambiguity flags. Shadow only:
prioritize candidate neighborhoods suggested by existing crossing-base periods,
their in-range integer multiples and the prior confirmed F0; retain every
65–1,000 Hz alternative. Compare the shadow winner to the original full-curve
winner at every publication. Do not pass generator truth into selection, promote
a harmonic hint to confirmed, or publish earlier into the renderer. This stage
can assess disagreements and selector work, not claim whole-callback savings.

Only if useful, a separately reviewed active-selection trial could keep the
full raw statistics/prefix normalization and perform an unconditional global
check every four original estimate ticks, plus immediate global selection on
reset, reacquisition/unvoiced evidence, confidence loss, crossing conflict,
ambiguity, reference switch or a range-boundary/challenger event. Four ticks are
116 source samples/2.6304 ms at 44.1 kHz, not a wall-time guarantee. A confident
octave lock can evade triggers until that audit, so record the worst full-check
gap and reacquisition error rather than claiming guaranteed robustness. This
still does not shorten cold confirmation or prove a CPU benefit.

Preserve the exact existing26-case tracker cohort, callback partitions1/37/128/
511, supported rates, reset/invalid/allocation checks and below-hysteresis
full-range fallback. A bounded first extension can use31 analysis fixtures at
44.1 kHz: pure/rich signals at F0{65,70,80,90,109.5,110,110.5,220,800,1000}
(20); H2+H3-only and H2+H4-only at65/90 (4); weak-F0/dominant-H4 at65/110 (2);
one110-Hz harmonic-order swap; and four65→130→65,90→180→90,110→800 and
220→silence→660 transitions. Freeze synthesis, levels, phase, silence, reset,
length and scoring before running; use original partition/arithmetic policies.

Score every sample: correct/wrong provisional and confirmed estimates,
abstentions, octave/subharmonic errors, retained alternatives, lower-F0 flags,
actual support/evidence ages, expiry and reacquisition. Ambiguous even-only
signals require honest ambiguity/abstention, not fabricated ground truth.
Before any acceptance, retain complete original17+20 engine/output/local/band/
quiet-HF/harmonic and stereo/routing gates, especially109.5/110.5, full-band
neutral/Mix0/Bypass, automation/reset/tails. Only after quality qualification
measure complete44.1-kHz/128-frame callbacks including cold/warmup/tails and
full-range fallback bursts, with headroom and deadline statistics. No thresholds,
failed fixtures or historical evidence may be relaxed or removed.
