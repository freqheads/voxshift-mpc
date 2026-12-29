# Proposed local VoxShift baseline / Released-entry53 audition

**Source-only draft, not executed.** Root must first review the completed
Released53 result and decide whether it supports an audition: meaningful entry
improvement with the retained short-gap regressions addressed. This draft
creates no session, reads no audio or answer key, launches no build/browser and
claims no listening acceptance. It adds no player, page, browser transport or
generic harness. The existing reference48-recovery50 audition stays untouched.

## Question and fixed material

Compare **SDK-oldglobal baseline versus Released53-enabled**, not a licensed
reference and not the Capture50/Source51/Fresh52 combinations. Ask the listener
whether the sudden lower-voice entry, loud short attack and pulsing improve
without introducing a different artifact. Earlier reference48 A/B preferences
do not apply to this new pair. Retain both complete clips and all unfavorable
sections; do not ask for another timestamp as a prerequisite.

| Material | Body frames | Complete frames, including established zero tail/framing | Rate / channels |
| --- | ---: | ---: | --- |
| Splice04 | 672,000 | 716,160 | 44,100 Hz / stereo |
| Splice06 | 1,282,909 | 1,327,104 | 44,100 Hz / stereo |

Use the established accepted Float controls: Output −3, Pitch −12, Formant −3,
Link off, Transpose, Drive 0, Mix 100%, Bypass off; fixed 128-frame callbacks,
original reset/FP/source/support policy, both phase flags false and the
confirmed-only 110 Hz gate. Preserve the full chronological 44,160/44,195-frame
zero suffixes. Do not crop, normalize, fit/compensate gain, align, resample or
change attack/drive. In particular, do not copy recovery50's extra reference
gain multiplication: both recordings here are already the direct plugin output.

## Freeze the completed result before producing assets

The executor must bind the final completed Released53 `result.json` by SHA-256,
not select hashes from an unsealed/live result. Require its original bridges,
natural-publication guards and cleanup to have passed. Freeze these fields for
each clip before rendering or staging:

```text
cases[id].roles["SDK-oldglobal"].complete_PCM_sha256
cases[id].roles["released53-enabled"].complete_PCM_sha256
```

The exact final result hash and candidate PCM values are deliberately pending
in this draft. Do not invent them or substitute Fresh52/Source51 output. The
baseline additionally remains bound to historical actual-SDK complete PCM:

- Splice04: `e8e46c1ec9aad01da05df9aa8f4334e1267dc9e5e9a7f7e71c738a077f6a23f4`.
- Splice06: `396272ab7eed9025986096b3c4a0ee7a03c3a608a915049464cb2b6c83bf21761b`.

When root authorizes acquisition, reuse the existing Released53 runner's
frozen source overlay, compiler argv, fixture/control preparation and DSP Lab
`render_float32` transport. Reuse `sdk_restore50.py`'s original-input/complete-
transport/PCM-identity composition rather than inventing another input policy.
Do not call its persistent `execute()` unchanged: that helper retains separate
inputs and SDK WAVs, whereas this audition retains only the final four assets.
Do not alter the sealed historical runners/results. A narrow acquisition
adapter, if needed, must get a separately reviewed source/argv manifest.

Already-existing SDK WAV bytes may be reused after exact full PCM validation;
identify them by known file identity rather than reading/disclosing the old
answer key. Otherwise regenerate the baseline with the same frozen transport.
Candidate output must be regenerated exactly to the completed53 PCM, never
approximated from an old file. The eventual executor owns this step; none of
these acquisition operations is performed by this draft.

Use DSP Lab `audio_workspace()` for temporary inputs, compiler artifacts and
four producer WAVs. Wrap outputs as unmodified IEEE Float32 stereo WAVs; use
the existing SciPy float32 writer composition if required. Verify every complete
interleaved little-endian Float32 PCM hash against the frozen result before
page creation. Record the newly produced WAV-container hashes independently.
Require four distinct recordings for the intended four-asset page; if any pair
is bit-identical, report it instead of changing headers to defeat deduplication.

## Exact shared page API; no new wrapper is required yet

Use published DSP Lab commit
`3160e600016fb92effabd4c3dd222598dac817c8`, with a verified noneditable install.
Its `listening.py` SHA-256 is
`fe36fb8a39690b646f574f787b1a1fc069b55873c102b83fa97d61e390b495f6`.
`prepare_ab` copies WAV bytes, validates optional WAV hashes, deduplicates by
hash and generates neutral Case 1/Case 2 labels. It does not decode, normalize,
render, collect preferences or start a browser.

After the preceding checks, the plugin-specific composition is only:

```python
from dsp_lab.listening import prepare_ab

# Paths/hashes below come from the root-reviewed acquisition receipt.
pairs = [
    dict(id="splice-04/drive0/released53", first=sdk04, second=released04,
         first_sha256=sdk04_wav_sha, second_sha256=released04_wav_sha),
    dict(id="splice-06/drive0/released53", first=sdk06, second=released06,
         first_sha256=sdk06_wav_sha, second_sha256=released06_wav_sha),
]
prepared = prepare_ab(
    pairs, private_root / "session",
    answer_key=private_root / "answer-key.json", seed=480406,
    metadata=dict(purpose="New SDK baseline versus Released53 qualitative audition",
                  source_result_sha256=reviewed_result_sha,
                  normalization="none", offset_frames=0))
```

This is a new comparison even though the declared seed preserves the existing
two-case order and enables reuse of the qualified duration assertions. Do not
reuse an old session id, answer key, response or assignment claim. Record and
validate the new private key after staging; do not expose assignments before
the user's feedback. The public labels remain neutral. This is qualitative
listening, not a formal blinded equivalence study or statistical score.

## Persistent ownership, privacy and cleanup

The only new persistent listening root is:

```text
measurements/listening/released53-01/                  mode 0700
    answer-key.json                                  mode 0600
    session/                                         mode 0700
        index.html                                   mode 0600
        session.json                                 mode 0600
        media/                                       mode 0700
            four opaque byte-preserved WAVs           mode 0600
```

Require this root to be new, nonsymlinked and inside the already-ignored
`measurements/listening` tree. The answer key is outside the public session.
Do not overwrite/reuse a partial or completed session silently. Validate
`case_count=2`, `asset_count=4`, complete frames/rates/PCM identities and final
WAV-container hashes. For the established 58-byte float WAV containers, the
four WAVs total 32,692,456 bytes; PCM equality is primary if a declared writer
has different metadata. Never change sample bytes to hit a container-size gate.

Keep concise provenance/browser receipts in a fresh evidence directory, not
duplicate persistent WAVs or inputs. After successful final-copy verification,
remove only this acquisition's scratch WAVs, original-copy inputs, arrays,
compiler output and temporary browser workspace through DSP Lab ownership.
Existing user inputs and the entire reference48-recovery50 session/key remain
untouched. Retain the new final page/four assets/key until the user explicitly
finishes this comparison; do not delete an active audition as ordinary scratch.
All audio remains local to this Mac; no upload, MPC copy or network audio.

## Reuse the existing muted browser checks

Use `dsp_lab.browser.browser_check`, not a new browser/player implementation.
The existing checks source is retained in
`evidence/blocked-pitch/dropout42/ab-listening47-actual-page01.json` (receipt
SHA-256 `9098776843d87187b3490f7906c9b24ab3c84331ec4a4549064c32631ab91c5f`);
its `checks_source` SHA-256 is
`d736b6df497d7ca2bfd6231b69dbd759834ab79cc64fa3099f1e436f49950500`.
Apply exactly page50.py's existing duration assertion insertion for
`{C0001:716160,C0002:1327104}/44100`; no new JS player/transport is needed.

As in `page50.py`, run the eight checks in DSP Lab's owned browser with every
audio element muted/defaultMuted and volume zero **before** play. Require
local file sources, valid full durations within one sample, one-player-at-a-
time behavior and pause on case switching. Check neutral labels, no assignment
data in the public manifest, file permissions and `git check-ignore`.
Snapshot page/assets' hashes/stats before and after; the checks must leave them
unchanged. Automated muted decoding validates page operation, not human sound
quality. Do not run the checks or create any session during this source task.

Reviewed source compositions for the future executor:

- `research/listening-recovery50/page50.py`, SHA-256
  `0355fdca1413ebc6cfd7f0d13909a48b1f81295b0386991877c8a7a7d2c59679`.
- `research/blocked-pitch/dropout42/listening-recovery50/sdk_restore50.py`,
  SHA-256 `2ed58357c047c332103586dff7dbbc1d827f85d579b3b992c671117d2a708c2f`.
- `research/blocked-pitch/dropout42/released-entry53-runner01/released53.py`,
  SHA-256 `f71e5ac79885107ba028394768881ca0daba2319a737543d55064cb22c8c1672`.

No adapter is executed or installed by this draft. Root can use this shared-API
recipe directly after its result review, avoiding another generic wrapper.
