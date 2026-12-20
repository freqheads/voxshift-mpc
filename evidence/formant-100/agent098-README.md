# Agent 098 — frozen finalist blind listening

Status: prepared and verified; no listener trials conducted.

Eight cases fixed before validation results: user-00 through user-03, each at Formant −6 and +6 semitones. Four trials per pair, 32 trials per session, 96 trials total. These are four vocal source stems/content families from one library; distinct singer identities are unestablished.

Public participant pages (share only the desired session subtree):
- /private/tmp/voxshift-f100-agent098/sessions/session-01/index.html
- /private/tmp/voxshift-f100-agent098/sessions/session-02/index.html
- /private/tmp/voxshift-f100-agent098/sessions/session-03/index.html

Facilitator-only mapping and full scalar provenance: report.json. Private seeds and answer keys: private/. Keep both away from participants, along with source paths and this handoff. Page responses must be exported before closing.

All 288 public WAV copies were independently rehashed against manifest source hashes. All 24 case assignments have all four A/B/X counterbalance combinations exactly once. Public page/session fields contain no processor identities, hashes, keys or grading answers. Keys use mode 0600 in a mode 0700 private directory. Verification details: verification.json.

Audio is unchanged full raw capture: no alignment, trimming, level normalization, fitted gain or removed startup/tails. Capture policy retains 250 ms preroll and 1 s tail, fresh process/instance, 48 kHz, block 128. Neutral impulse calibrations and reported latencies are recorded per finalist and for baseline acquisition in report.json; calibration offsets are NOT applied to these listening stimuli.

Baseline acquisition measured impulse delays: reference 2419 samples, original candidate 2048 samples; reported latency reference 2417, original candidate 2048. Its fixed measurement offset was −371 frames.

Timing, silence, startup, tails and baseline coloration can cue raw processor discrimination separately from the incremental formant transformation. Four trials per pair provide counterbalancing, not a powered equivalence study. No discrimination result, preference, sonic-equivalence finding or listening verdict is asserted.

No source/model/tuning changes, reference binary inspection, audio committed to Git, or generic infrastructure duplication. Existing comparison/formant_listening.py delegates randomization, opaque copies and page creation to dsp_lab.listening.prepare_abx.
