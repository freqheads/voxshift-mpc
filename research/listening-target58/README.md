# New previous/revised VoxShift listening session

The persistent local page is:

`measurements/listening/target-level58-01/session/index.html`

This is a new blind comparison between clean2cd and candidate58 ON. Both
recordings use VoxShift. It is separate from the earlier reference A/B and
Released53 sessions. No A/B assignment has been read or disclosed. Keep the new
session until the user finishes this review; it is explicitly retained private
audio, not disposable experiment scratch.

The staging adapter reproduces only the four **already completed production**
artifacts in the retained incomplete natural-run01. Its exact full PCM hashes
and complete TRACE0 metadata must match before WAV creation. Artifact
reproduction does not replace the earlier measurements or remove their failure.
All original body/startup samples, accepted controls, levels, tails and framing
are preserved: 716160 and 1327104 stereo frames at 44100 Hz. There is no crop,
fade, normalization, alignment, gain fitting or new audio generation.

The existing Released53 adapter supplies PCM/provenance helpers and the browser
phase; DSP Lab supplies Float host transport, workspace cleanup, randomized
blind player generation and browser lifecycle. The consumer checks derive from
the existing eight muted checks, with order-independent duration assertions
and the explicit new-comparison banner. Player/browser infrastructure is not
copied into this repository.

Source plan SHA-256:
`f607c9d187920ad9d4b2ff93075e1170348c47362bd20206baa6bc99f23b4477`.

Staging succeeded in 21.84 seconds; all four copied WAVs independently preserve
the completed Float PCM. The first restricted Chrome launch exited before
readiness; its failure is retained as `target-level58-listening-browser01.json`.
The same authorized muted checks then passed 8/8 in the permitted local browser
environment, with `target-level58-listening-browser02.json`. Both older public
sessions and the new persistent files remain unchanged by those checks. All
producer/browser scratch was removed. No key was read or hashed.

Receipts are in `evidence/blocked-pitch/dropout42/`:

- `target-level58-listening-stage01.json`
- `target-level58-listening-browser01.json` (retained launch failure)
- `target-level58-listening-browser02.json`

The source adapter uses only local files and loopback browser control. Private
audio remains on this Mac; nothing was attached to chat, uploaded or transferred
to MPC. Browser checks establish page/media availability while muted. They do
not establish human listening acceptance, a pulse fix, broad sound quality,
CPU performance or production qualification.
