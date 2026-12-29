# Adaptive73 current-policy diagnosis

The unchanged Adaptive71 tracker completed **42 diagnostic captures**, six
builds and 126 protocol checks under production and disabled contraction.
Every check passes; all fifteen runtime workspaces are physically absent.
This diagnoses existing behavior. It changes no ranking, confidence, history,
queue, renderer or production default, and does not reverse prior quality
failures or establish a CPU/deadline or listening result.

The [reviewed scalar summary](summary.json) retains every case, all reason
counts and bounded witnesses. The execution plan, raw case ledgers and cleanup
receipts are local research archives, not public Git payloads. Their hashes
remain in the summary. Generated full traces, curves and diagnostic JSONL were
removed after each case. No private recordings were used.

## What was observed

Seven existing inputs are reused exactly: the original weak-110/dominant-fourth
case at 44.1 kHz, both weak-110 phase cases at 48 kHz, noisy and noiseless
weak-110-to-physical-440 transitions at 44.1 kHz/phase 0.37, and physical/pure
440 Hz nulls at both rates. All use 128-frame partitions and the actual current
70 Hz–15 kHz analysis feed. Authored truth remains outside the tracker.

OFF and uninstrumented ON match the sealed parent Adaptive71 payloads. The
passive observer leaves every original 227 field and complete curve byte exact
to uninstrumented ON. Every diagnostic publication pairs exact source/estimate
clocks, exact original OFF period and exact actual ON chosen lag, period and
confidence. All six original producer counters match the passive short-stage
reason totals in aggregate.

That last check is aggregate: authoritative per-publication short-fit reason
identity is not separately checked against cumulative producer-counter deltas.
The reason records are therefore an aggregate-checked C++ passive replay, not
a stronger direct observation of every private branch. Generic fitting uses
the immutable DSP Lab runtime58 helper with its supported bounds. No refused
or negative fitted value is converted to an optimistic zero.

## The 48 kHz blocker is the current relative-score predicate

Both phases and both floating-point policies agree:

| Observation per case/FP | Count |
| --- | ---: |
| Supported short fits | 1,761 |
| Later candidates satisfying eligibility and the integer-multiple family | 8,785 |
| Those family candidates failing the factor-four raw-center comparison | 8,785 |
| Accepted reranks | 0 |

The later-family shared fits all return status `refined`. Thus these controls
are not blocked by the short helper's offset range or exact-period guard. The
current code still compares the short fitted score with four times a later
**raw integer center**; the independent family and eligibility conditions pass
for the rejected candidate records.

One bounded early witness at 48 kHz/phase 0.37, frame 1,506, has:

| Quantity | Value |
| --- | ---: |
| Short lag / fitted period | 109 / 109.09545261316302 samples |
| Short fitted score | 0.00017996579161451803 |
| Later family lag / period | 436 / 436.37197488263774 samples |
| Later raw center | 0.00028914547122816796 |
| Four times later raw center | 0.0011565818849126718 |
| Later shared fitted score | 0.000060480416770479283 |
| Family separation | 0.03902056682570605 cents |

Even four times the later fitted score still exceeds the short score at this
**early** publication. Replacing a raw center by a fitted score therefore does
not by itself prove immediate recovery or a whole-case repair. The bounded
numeric witnesses are early records, not a steady-state proof.

The 44.1 kHz weak-fundamental positive control retains 1,778 reranks. Its 1,778
successful true-family longer fits have status `rawNegativeValue`: the original
policy correctly uses the nonnegative raw center, not a negative fitted
minimum. A future rule requiring every long fit to refine successfully would
discard that existing correction. Refusal semantics and fallback behavior need
their own full controls; this diagnostic does not select a replacement policy.

## The remaining noisy confirmation gaps follow selected-frequency switches

For the 44.1 kHz noisy transition at phase 0.37, both FP policies show:

| Active-body observation after first confirmation | Value |
| --- | ---: |
| Confirmation gaps | 36 |
| Total unconfirmed gap duration | 1,276 frames / 28.934240 ms |
| Maximum individual gap | 58 frames / 1.315193 ms |
| Cold unconfirmed prefix, reported separately | 1,411 frames / 31.995465 ms |

The whole transport has 36 stability-reset withdrawals following selected
frequency jumps over 35 cents, plus one selection-unvoiced withdrawal. The
sealed parent body has exactly 1,382 unavailable selection frames, equal to
its entire readiness-masked prefix, and no invalid available selection. There
is therefore no additional post-readiness unvoiced/low-confidence selection
gap in that active body. Parent counts locate 36 confirmation losses in the
body and one in the appended tail (frame 53,176). These saved scalars support
the active-body losses as stability resets rather than energy outages.

The bounded contexts show the selected lag switching between approximately
440 Hz and 110 Hz, stable count falling to one, and confirmation returning
after the next stable publication. All gap and cause counts are retained;
first-twelve contexts alone are not used to establish all-gap causation.
Crossing disagreement is recorded, but the declared stable-YIN preference
does not use it as an independent veto.

The noiseless transition has two body gaps totaling 58 frames, with maximum
29 frames (0.657596 ms). The steady 44.1 kHz weak positive control and both
48 kHz weak controls have no subsequent active-body confirmation gaps. The
48 kHz estimates remain wrong despite that continuity: zero gaps are not a
pitch-accuracy pass. Both pure/physical-440 nulls retain no reranks.

Gap intervals begin only after a previous available confirmation. The cold
prefix and the appended-zero-tail intervals are separate. Body/tail overlap
counts are not additive, and right censoring is explicit. These intervals are
unavailable **pitch evidence**, not measured audio silence, callback misses,
fixed buffering or physical monitoring delay. Four independent in-memory
interval-accounting tests pass; they are not additional DSP captures.

## Provenance and remaining work

| Artifact | SHA-256 / commit |
| --- | --- |
| Plan03 | `001de065682a7d93afb0af8551d67a9938eb84e87544433555c085a944b6f64a` |
| Complete result | `b67053ca1eab89cec08bb3291b4e712f0103e634df0c96000e5d9983302a23b1` |
| Unchanged tracker | `7bf88cd08b53e2fac8832d98bb2bfe2c28fc0fac05964c506f0101973dd7c615` |
| DSP Lab tools | `3160e600016fb92effabd4c3dd222598dac817c8` |
| Explicit research runtime | `58b0d3df78611089b80d910fad3a3295360c69d2` |
| Saved-scalar body/tail cause crosscheck | `fd871244f6b79e09d87f8fb9144acee2737f60ea8ea99d9db701647de7fbbbe8` |

Plans01/02 remain unexecuted preparation history; plan03 ran once. No completed
observation was replaced by a favorable retry. Independent confirmation-gap
accounting, failed prior gates, raw identities and the bounded early witnesses
remain visible. Any new selector must be separately frozen and tested against
all previous controls plus fractional-period nulls. There is no new policy,
listening, zero-miss, host/device or production acceptance from this study.

## Dependency-origin addendum

The historical whole-tree runtime58 label above omits one additional header.
[Fresh installation and origin verification](../adaptive75/HEADER_ORIGINS.md)
identify the byte-exact parabolic helper as published tools316. Original
source, result hashes, measurements and failed gates remain unchanged.
