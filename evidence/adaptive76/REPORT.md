# More verification samples help noise but can preserve the previous pitch

The unchanged Adaptive75 diagnostic completed62 tracker captures and62 offline
replays. All complete tracker traces, curves, guard payloads and metadata match
the archived75 results exactly. Independent reconstruction also matches all
48,488 original comparisons and earliest fitted selections exactly.

Adding midpoint comparisons helps some weak/noisy evidence, but it can also
overturn a correct rejection immediately after the fundamental changes. Six
retained counterexamples reject the proposed automatic63-pair rescue. A
separately declared youngest-eight-reference conjunction also retains two
counterexamples and is rejected. Neither proposal ran as a new tracker or
changed production behavior.

The [scalar summary](summary.json) retains all62 case/policy outcomes, the six
specific63-pair counterexamples and the subsequent fixed-conjunction check.
This is diagnostic evidence, not an improved algorithm, listening acceptance,
callback timing, zero-miss qualification or a new latency result.

## Fixed run and exact controls

The31 existing fixtures comprise12 weak-to-absent cases, four harmonic-dominance
cases, eight actual octave-change cases and seven named weak/pure/noise/silence
controls. Both original FP contraction policies ran once, without retry or
fixture/threshold changes. The source and probe from75 remain unchanged.

| Control or work count | Result |
| --- | ---: |
| Builds, including both replay builds |4 |
| Unchanged75 tracker captures |62/62 |
| Offline replay executions |62/62 |
| Exact complete trace/curve/guard/metadata bridges |62/62 |
| Exact original32 and earliest-policy reconstructions |48,488/48,488 |
| Successful offline sinc tap accumulations |2,158,621,824 |
| Hard/protocol mismatches |0 |
| Whole run, including compilation and scalar analysis |46.808490s |

The wall time is the run duration, not CPU benchmark evidence. The operation
count belongs to offline replay and would be unsuitable as a callback-cost
claim. No renderer, reference plugin, natural vocal, device operation or private
recording was used in this diagnostic.

Every proposal was evaluated on the original32 ages, a nested63-age grid,
all688/752 supported integer reference ages, and four fixed long-period offsets
on the original32 ages. Four chronological eight-pair groups reused original
reads. All scores were usable in this particular cohort. Raw reference energy,
energy/pairs, actual support and both energy predicates remain explicit.
The analogous1e-5 RMS predicate uses `E > pairs*1e-10`; the separate literal32
sum predicate uses `E >32*1e-10`. Their retained keep-count marginals coincide
in this run; their definitions are not interchangeable.

## Benefit and risk are separate

These are proposal publications, classified against current authored truth
within35 cents. They are not distinct audible events or measured dropouts.
The two FP policies have identical category and alternative-keep totals.

| Both-policy original75 classification | Publications |
| --- | ---: |
| Accepted:long proposal correct, earliest selection wrong |28,270 |
| Accepted:earliest correct, long proposal wrong |256 |
| Vetoed:earliest correct, long proposal wrong |19,858 |
| Vetoed:long proposal correct, earliest wrong |102 |
| Vetoed:both wrong |2 |

| Both-policy hypothetical replacement | Keeps correct long proposal | Keeps wrong long proposal |
| --- | ---: | ---: |
| Original32 |28,270 |256 |
| Nested63 |28,352 |260 |
| All supported integer ages |28,364 |266 |

These are complete replacement marginals. They do not establish exact rescue
counts for a veto-only escalation. The runner retained truth-category by
alternative-keep counts, but not their full joint intersection with each
actual keep/veto. Exact overall rescue/regression intersections therefore
cannot be reconstructed from those marginals after scratch cleanup. The
summary reports mathematical bounds and specific retained witnesses instead
of inventing exact intersections. In particular, nested63 rescues at least82
of102 actual false vetoes, with an unrefined marginal upper bound102. The
counterexamples below directly prove harmful rescues independently of that
accounting limitation.

For noise RMS0.001, each row is one FP policy; both policies agree:

| Rate/phase | Actual false vetoes | Actual accepted correct-long proposals | Nested63 total correct-long keeps | False-veto rescue bounds from marginals |
| --- | ---: | ---: | ---: | ---: |
|44.1kHz/0 |14 |848 |859 |11–14 |
|44.1kHz/0.37 |14 |847 |858 |11–14 |
|48kHz/0 |14 |836 |848 |12–14 |
|48kHz/0.37 |6 |844 |850 |6 exactly |

Retained witnesses further show that44.1kHz/phase0.37 frame1585 and48kHz/phase0
frame1602 remain rejected by63 pairs, although the contiguous grid accepts
them. Thus even the improved sparse grid does not uniformly remove weak/noisy
false vetoes. These descriptive observations do not waive existing gaps or
response gates.

The selected physical440Hz and400Hz pure-tone controls keep every correct
veto under both63 and contiguous comparisons. Sine65, noise and silence have
no proposals in this subset. Those controls do not establish all154-fixture
acceptance; the low-boundary errors recorded by75 remain unchanged.

## Counterexamples reject automatic63-pair escalation

At48kHz, the weak110Hz component is removed at source frame28800; physical
440Hz remains. The original32 verifier correctly restores the approximately
440Hz earliest selection at these publications. Nested63 would instead keep
the stale approximately110Hz proposal:

| Phase | Frame | Original Es/El | Nested63 Es/El | Authored event inside tap support |
| --- | ---: | ---: | ---: | --- |
|0 |28994 |3.360863 |4.393319 |Yes |
|0 |29026 |3.343712 |4.857894 |Yes |
|0.37 |28962 |3.643501 |4.297793 |Yes |

Each exists under both FP policies:at least six specific new wrong publication
decisions for the proposed veto-only rescue. All supported integer ages also
accept these wrong proposals. A larger evidence set does not make history
stationary. The veto-only proposal preserves original75 acceptances, so the
occasional wrong acceptance that a complete63-pair replacement would remove
cannot offset these additional errors.

Exact local witness records are in
`diagnostic-run01/production-weak110-to-pure440-noise0.001-fs48000-phase0.json`
at frames28994/29026 and the phase0.37 file at frame28962, with corresponding
`off-...` files. The public summary copies their settings, support interval,
scores and bounded quarter observations. Local scalar files also retain the
original32 per-age energy/error contributions; dense traces and query payloads
were removed.

## Recent references alone do not isolate recent history

After the63-pair rejection, one independently declared fixed hypothesis
required the youngest eight original references to pass the same RMS,
residual-floor and factor-four predicates before evaluating nested63. Its
hypothesis SHA is
`40cf14cad18035018038bcc33a42e9a17706f9016b5f648141aa536017d44a33`.
This was explanatory reuse of retained76 witnesses, not a holdout or a new run.

At48kHz/phase0.37 frame28962, youngest-eight reference energy is
0.14239493065181721, normalized short error0.0002781542682789834 and long
error0.00005461928448665554. It passes the1e-5 RMS and1e-6 residual floors;
its ratio5.092602 exceeds4. Nested63 also passes. The conjunction therefore
still makes the wrong approximately110Hz rescue under both policies and is
rejected without trying other quarter counts or thresholds.

The key geometric limitation is that a young reference is compared with samples
one long proposed period further in the past. At that frame, the note change
is only162 samples old while the proposed long period is about436.36 samples.
Young references do not imply that their delayed partners describe the new
segment. Source-event annotations show mixed support; analysis-filter memory
means those annotations are not a stationarity certificate or an online detector.

## Period-offset contrasts do not supply a separator

The fixed±0.25/±0.5-sample long-period offsets reject both the three harmful
rescues and the retained beneficial noisy-veto rescues. Across each of the four
noise0.001 rate/phase cases, all four offsets keep zero correct-long proposals.
The offsets therefore do not distinguish the desired and undesired rescues.
They were not optimized, and no narrower offset or threshold is selected from
these results.

Quarter ratios also overlap:some beneficial witnesses have a weak youngest
quarter, while the harmful phase0.37 witness has a strong one. The present
evidence does not support a hand-tuned chronological-quarter rule.

The next causal diagnostic should explicitly label all three read coordinates
and their sinc taps relative to authored source events, then compare matched
constant-source, removal and genuine octave-change controls. It should separate
reference recency from delayed-partner recency and compare the actual fitted
periods with offline authored-period controls to distinguish fit error from
mixed history. Authored truth/events would remain diagnostic-only inputs,
never tracker inputs. Freeze that design separately, retain full joint
actual-disposition/alternative-decision/truth counts and keep all154 original
quality gates. No further candidate or evaluation ran for this report.

## Provenance and cleanup

| Artifact | SHA-256 |
| --- | --- |
| Reviewed/executed plan |`7344dacdbaa1dfad8c66d761b343b586faa2f4434790914147901f46f7196eac` |
| Complete local result |`252102063575792bf0cf8cdf6ba3cd9ed4c738ad4cc6c2540cbbd3c7a25cc8da` |
| Executed runner |`7ec83ca94bf4a99f2be8bf50c179b21589c27ff45f37cfdd54f41ba1ce654b04` |
| Replay source |`5797b91a47afa443437f8dcf4500678b1fb22da30928a99b9c580482cf2ba7bc` |

All63 runtime workspaces are absent. Plans, scalar cases, hashes, source and
the three historical verification environments remain. Cleanup of the ended
101-file source/framework/header export is recorded separately in the local
`cleanup-receipt.json`; no source environment, reference fixture, other task
or installed plugin is removed. Completed plan paths are provenance; prepare
a fresh reviewed plan to recreate disposable exports for a future execution.
The verified removal contained101 files/1,111,918 bytes; the cleanup receipt SHA
is `719d7104d6b86f5dbdc7d96a258a307d0a6e2a7ecbaa0cffef4bb8b0cc13cb73`.
The exact executed prospective README is preserved locally before adding its
completed-run status; executable runner and replay source remain unchanged.
