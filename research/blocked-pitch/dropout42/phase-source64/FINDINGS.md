# Four-role phase/source attribution64

This fixed cohort completed36 captures and8 builds once, in179.50 seconds,
under the reviewed300-second bound. All193 structural/control checks passed.
The result is `evidence/blocked-pitch/dropout42/phase-source64-attribution-run01/result.json`,
SHA-256 `22345bccaface20ce85e5af9d7aad193e448551a8aa5ed36ce9992b4149fc6f6`.
The36 captures comprise16 full04/06 vocal captures,8 stationary/5 Hz AM captures
and12 identity/Mix0/Bypass captures. All DSP Lab build, trace, table, clock and
intermediate-audio workspaces are physically absent.

The first role bit enables birth h1 target alignment; the second enables
generation-owned source clocks:

| Role | Birth target offset | Source clock |
| --- | --- | --- |
| 00 | Original | Original |
| 10 | h1 birth alignment | Original |
| 01 | Original | Generation owned |
| 11 | h1 birth alignment | Generation owned |

00 reproduces retained literal2cd full PCM, all169 trace fields and complete
same-TRACE metadata. Common tracker/geometry/W/raw-table invariants pass across
all roles. Gain, innovation and source clocks are exact across birth-only
pairs10/00 and11/01. Raw target reads/offsets remain exact across source-only
pairs01/00 and11/10. Direct source-clock recurrences, role-aware Float stem
reads, safety counters, actual control mappings and all null routes pass.

Birth alignment is exercised: new target offsets differ from their literal
source offsets in6,582/6,645 births for04 and13,093/13,136 for06. Actual target
read hashes change in both birth-only contrasts. These are observed offsets,
not exact solver-qualified/fallback counts or evidence of auditory improvement.

The known stationary and5 Hz AM controls retain the same complete source-F0
trajectory in every role (maximum source errors0.014/0.497 cents). Their raw
local90–130 Hz and global50–2000 Hz output FFT peaks are110 Hz in all roles on
the declared[0.6,1.8) support. Unfitted complex110 Hz harmonic projections are
retained. This supports the intended octave-down behavior for these controls;
no universal output-spectrum, voice-quality or pitch-accuracy claim follows.

Natural pooled final-output source-relative adjacent RMS changes are mixed:

| Clip/role | 10 ms p99/max dB | 50 ms p99/max dB |
| --- | ---: | ---: |
| 04/00 | 2.819/4.751 | 2.372/2.723 |
| 04/10 | 3.093/4.248 | 2.453/2.813 |
| 04/01 | 2.844/4.833 | 2.375/2.723 |
| 04/11 | 3.073/4.279 | 2.468/2.907 |
| 06/00 | 3.154/6.128 | 2.580/2.754 |
| 06/10 | 3.624/6.009 | 2.872/3.648 |
| 06/01 | 3.135/6.117 | 2.583/2.754 |
| 06/11 | 3.676/5.981 | 2.872/3.646 |

These unchanged10/50 ms statistics are descriptive, not an auditory pulsing
score. All10/20/50 ms component cross-energy windows, final partial supports
and direct20 ms full-output entry summaries remain in the raw result. No
normalization, crop or phase/gain/delay/polarity fitting was applied.

Exact read-only gate reconstruction shows that confirmed evidence below the
110 Hz rendering floor accounts for only638/580 body frames and0.0665%/0.0713%
of original stereo source energy in04/06. Unconfirmed states account for
397,399/721,469 frames and21.684%/11.096% of source energy. All original body
frames, including quiet/unvoiced sounds, contribute; these are not tracking
error percentages. There are no confirmed nonfinite or above1000 Hz frames.
The predicate matches exactly in every role. Direct reason clocks and fixed04
windows are retained without inventing unconfirmed subreasons.

Eight explicitly requested full engine output WAVs plus a manifest are kept
locally under `measurements/diagnostics/phase-source64-run01/`, with actual
accepted controls, body/tail/framing intact. They are not a listening stage and
must not be checked into Git. No new question, key access, device operation,
CPU/deadline claim, default enablement or release promotion occurred.
