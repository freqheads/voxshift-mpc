# F400 agent097: listening preparation checkpoint

Status: **PREPARED ONLY; waiting for root's explicit SAME097 signal.** No F400
private manifest, reserved input/audio, reserved output or private source map has
been accessed. No plugin has been hosted. No installation, merge, comparison
framework change or production change has been made.

The declaration preceding any fresh access is the same eight cases for every
finalist: user-00, user-01, user-02, user-03, each at formant -3 and +3. There are
four trials per pair, hence 32 trials per session. Each pair receives every
crossing of first/second A assignment and A/B X choice exactly once. Trial order
is shuffled by DSP Lab. Separate original and B088 sessions are labeled
**Calibration baseline**; finalist sessions are labeled **Finalist comparison**.
Exact finalist identities and captures are unknown at this checkpoint.

The thin policy adapter `prepare_f400_listening.py` calls the installed existing
`dsp_lab.listening.prepare_abx`. It implements no playback page, ABX assignment
scheme, transport, capture, audio transformation or grading. DSP Lab at the
consumer pin `ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634` supplies those listening
mechanisms. Its installed `listening.py` SHA-256 is
`88f97e96063eb20259d602a1266aaa7136e3b60d5ae236edb45f12f84fc49f5c`.

After SAME097, the adapter requires a complete frozen finalist set and retained
agent096 validation outcome (successful or failed). Every frozen finalist stays
in the listening set. There is no post-result reselection or omission. The
private source map must be under this directory's `private/` child, which is
outside Git. It and keys are owner-only; keys, source paths/hashes, processor
identity mappings and assignment seeds remain outside `public/`. Public session
directories and media filenames are opaque. Only code, this declaration and
identity-safe scalar summaries are suitable for Git.

Raw captured WAV files are copied byte for byte. No gain, level normalization,
delay/phase/polarity fitting, trimming, warmup removal or tail removal is allowed.
DSP Lab's page explicitly discloses audible startup, latency, level and tail
differences; these can supply discrimination cues. The page also states that
failure to discriminate does not establish sonic identity. Independent formal
listening additionally requires restricted key/source access: tools and waveform
inspection can unblind a technically able listener. No listener responses or
listening verdict exist at this checkpoint.

After actual authorized preparation, adapter checks include every source hash
before/after, every public WAV hash against its original capture, 32 trials and
96 audio copies per session, complete per-case A/B × X counterbalance, distinct
X filenames, separate keys and restricted public text fields. Failed/partial
preparations are retained rather than overwritten. These actual-capture checks
have not been claimed or run now.

## Commands

Public preparation check (does not accept a private map):

```sh
/private/tmp/voxshift-formant-env/bin/python /private/tmp/voxshift-f400-agent097/prepare_f400_listening.py --check-plan
```

Only after root sends SAME097 and supplies the private source map:

```sh
/private/tmp/voxshift-formant-env/bin/python /private/tmp/voxshift-f400-agent097/prepare_f400_listening.py --same097 --private-source-map /private/tmp/voxshift-f400-agent097/private/source-map.json
```

Use `timeout_ms=900000` for that aggregate command with outer functions yield
1000. Do not run preparation before the complete freeze and retained agent096
validation. This checkpoint stops before that authorization.

## Private map schema (no actual identities or paths at this checkpoint)

The map has schema `voxshift-f400-listening-sources-v1`, booleans
`freeze_complete`, `validation_retained`, `same097_signal_received`, a lower-case
64-character `freeze_sha256`, a deduplicated `frozen_finalist_ids` list (1–3),
and a `sessions` list. The sessions contain every frozen finalist with
`kind: finalist`, plus `kind: calibration` entries with `processor_identity`
`original` and `B088`. Each session contains `processor_identity` and exactly
eight `pairs` covering the case IDs `user-00/formant-3`,
`user-00/formant+3`, …, `user-03/formant-3`, `user-03/formant+3`.
Each pair has `case_id`, the sealed `prepared_input_sha256`, a `reference`
object and a `processor` object; each
source object has an absolute capture WAV `path` and its sealed `sha256`.
Prepared-input and reference-capture hashes for each case must agree across
every finalist and calibration session.
This file must remain private and outside Git.
