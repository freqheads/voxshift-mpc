# Persistent recovery of the Reference48 listening comparison

The user could not reopen the temporary comparison after the local temporary
files disappeared. The original listening responses and their unblinding remain
in `evidence/blocked-pitch/dropout42/reference48-listening-run01/`. Both answers
were B: the reference on Case 1 / Splice04 and VoxShift on Case 2 / Splice06.
Do not ask those two preference questions again or infer that either output was
pulse-free.

Use the existing ignored location
`measurements/listening/reference48-recovery50/` for the replacement, with a
0700 root, a `session/` subdirectory and an `answer-key.json` outside that public
session. Files should be 0600. The repository already ignores `/measurements/`;
no Git configuration or additional ignore rule is required.

Recreate the two Drive 0 pairs using the published DSP Lab
`prepare_ab` API at full commit
`3160e600016fb92effabd4c3dd222598dac817c8`. The unchanged pair order is
Splice04 followed by Splice06, with `first=SDK`, `second=fixedFloatReference`,
and seed `480406`. Verify the resulting assignments against the recorded
unblinding instead of assuming that a particular button means one processor.
DSP Lab owns page/player generation and asset copying; this recovery adds no
page implementation.

The reference view uses only Float32 multiplication by
`0.707945704460144` (bits `ee3b353f`). Preserve complete 716160 / 1327104-frame
stereo timelines at 44100 Hz, including the existing one-second chronological
zero tails and framing. Do not crop, normalize, fit a level, infer an alignment
from the ambiguous reference onset, resample, or change controls.

All four regenerated final WAV and complete PCM identities must match the
historical identities in `PAGE_PLAN.json` before calling the page an identical
restoration. If ordinary licensed recapture is nondeterministic, retain that
failure and label the replacement a new recapture; do not reuse the earlier
session identity or claim that earlier preferences qualify its new audio.

The final four assets total 32,692,456 bytes. Temporary fixed-gain views and
build/capture scratch are disposable after final copy and PCM verification.
The persistent final session remains active until the user supplies the
requested approximate timestamp or explicitly finishes that review. Do not
retire it as ordinary completed scratch while the user still needs it. Raw
capture retention is owned by the acquisition coordinator and is separate.

Before sending a replacement link, verify four complete WAV identities and
durations, neutral Case 1 / Case 2 labels, recorded assignments, local playback,
case-switch pause behavior, file modes, and `git check-ignore` on the final
audio paths. Use DSP Lab's existing muted browser checks; no audible automated
playback, external requests, uploads, or answer-key disclosure is needed.

This is a source-only recovery plan. No WAV was decoded or staged, and no host,
renderer, build, browser, device installation, or restart was run by the page
planning agent.
