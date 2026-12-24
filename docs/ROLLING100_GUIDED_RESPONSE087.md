# Guided renderer: measured dynamic response

The final guided stereo renderer has zero fixed output buffering, but this
study does **not** qualify universal transformed response below 5 ms or a
production-default change. Cold starts and changing notes remain significant
limitations, even with the final source-origin, natural-envelope profile.

The frozen engine is the actual `GuidedStereoRealtimeEngine` from worker077:
core SHA-256 `0f98563c5576017191911d2df8e0501689dd05a86ff75c09b201d55f95d62207`,
guided header `f8930510c1b776ef73cfa6e2c1f47b15b9dee766832357b4d8a9a81fb9ff8dd5`,
and immutable DSP Lab `c9708385e89e8054c9dfe0c6010d3214826f5036`.
Canonical source, presets, controls, UI and installed plugins were not changed
by this study. This is a compiled standalone DSP test, not a native plugin,
VST3, MPC, CPU or listening test.

## Preserved objective and prospective cohort

All 15 input pairs from [worker058](ROLLING100_SOURCE_ORIGINS_RESPONSE.md)
remain an exact prefix: source bytes, random event frames and all 75 original
window families with their four calibration controls match exactly. The renderer and its setup
change to the final guided077 profile. This comparison does not isolate the
effect of stereo guidance from the changed envelope and pitch-selection policy.

Before calibration, compilation or capture, the study froze 36 pairs:

| Cohort | Pairs | Purpose |
| --- | ---: | --- |
| Original warmed 058 inputs | 15 | Preserve the existing response question |
| Cold 110, 220 and 800 Hz onset, P = F = ±12 | 6 | No pre-onset source history |
| Warm 5 Hz AM, three sources | 3 | Tag recognition under changing level |
| 110→220 and 220→110 Hz | 2 | Tag starts at the note change |
| Neutral→four extreme Pitch/Formant combinations | 4 | Both paired paths receive the same control event |
| Independent 110/220 Hz stereo, one tagged channel | 4 | Observe each audible channel separately |
| 44.1/96 kHz note change | 2 | Repeated-input determinism and sampled tracking only |

The original analytic source gain and .01 tag amplitude remain explicit. No
candidate-dependent gain, alignment, polarity correction, limiter or output
normalization is applied. Cold and note seams are retained. The two cross-rate
pairs intentionally repeat an identical input and do not reuse the 48 kHz
recognizer as a calibrated cross-rate response metric.

The observer is unchanged: rectangular 1/2/5/10/20 ms windows, 12-sample scan
spacing, rank 5, Gram leakage ≤ .25, condition number ≤ 10, raw target
amplitude ≥ .001 and at least twice the unshifted source-band amplitude. A
96-frame recognition run is reported at its later confirmation endpoint.
Calibration is shared only for identical source/tag/Pitch/event keys. Of 95
unique window families, 88 qualify. The seven unqualified short downshift
windows receive no candidate verdict. All wrong-source and zero controls
remain unrecognized, and delayed controls never recognize before their known
480-frame delay.

## Results and limits

Every one of the 72 initial captures reports zero fixed output delay. All 36
paired output prefixes are exact, final output matches its stem exactly, and
the four declared model/history/filter failure counters remain zero. Those
contracts do not establish correct transformation or acceptable latency.

For cold equal-Pitch/Formant cases, the earliest calibrated **final-output**
96-frame tag-recognition run confirms at:

| Source | −12 | +12 |
| --- | ---: | ---: |
| 110 Hz | 39.50 ms | 60.00 ms |
| 220 Hz | 21.50 ms | 21.00 ms |
| 800 Hz | 11.25 ms | 11.25 ms |

The 110→220 and 220→110 Hz note changes first confirm at 20.50 and 28.00 ms.
Warm AM cases confirm at 11.25, 7.25 and 4.50 ms for 110, 220 and 800 Hz.
The original warmed cohort includes 4.25 and 4.75 ms confirmations, alongside
later or absent confirmations. A first short recognition run does not prove
continuing recognition or settling; every per-window result is retained in
[the scalar evidence](../evidence/rolling100/guided-response087.json).
Periodic-only results remain separate from final output and cannot replace it.

The sampled internal source estimates help locate a distinct acquisition
limitation. In the cold 110 Hz case, a model first appears at event +279
samples (5.81 ms), while the first sampled voiced source estimate within
25 cents appears only at +1,666 samples (34.71 ms). The transient source error
reaches 3,816.87 cents. For cold 220/800 Hz, the first sampled correct source
and model appear at +834/+354 samples (17.38/7.38 ms). These are sampled
diagnostic observations, not independent output F0 or exact acquisition bounds.

For the note changes, first sampled correct source observations occur at
16.71/21.38 ms. A model already marked valid immediately after the event can
still describe the previous note. The 44.1/96 kHz tracking witnesses first
sample a correct new source at 16.64/16.38 ms; no transformed-feature latency
claim is made for these two rate witnesses.

For the original warmed 65/110/220/800 Hz cases, post-tag internal estimates
remain within .26 cents of their known sources. That improves the observed
tracking behavior relative to the older 058 profile, while final-output band
recognition still has mixed results. This is not an independent output-pitch
acceptance result. The maximum raw output peak is **4.69556 FS**, retained
without limiting or normalization.

The additional dynamic fixtures are exploratory extensions. Known-tag
recognition cannot qualify complete F0/formant behavior, arbitrary musical
transients, stereo crosstalk, audibility or listening quality. Four zero failure
counters do not cover every newer mechanism. These results supply concrete
production blockers; they do not justify a universal higher analysis cutoff.

## API and reproduction

[`comparison/rolling100_guided_response.py`](../comparison/rolling100_guided_response.py)
is a plugin-specific adapter. DSP Lab owns float transport, generated signals,
projection, scratch lifetime and provenance. The archived 058 four-module
import closure supplies the original fixture and recognition functions;
working adapters from another campaign are never substituted.

`prepare(args)` takes absolute `source`, `reference` and fresh `output` paths.
It accepts the reviewed source hashes, copies source/observer/probe dependencies,
declares every fixture and hashes all inputs before processing. Existing output
directories fail. `run(args)` takes `freeze` and fresh `output` paths, verifies
all bindings, calibrates before capture and uses a fresh engine per input.
Every capture uses an actual 128-frame loop, unity gain, Transpose, Drive 0,
Mix 100%, Link off and Bypass off, with the declared P/F control sequence.

The probe stores its 9.4 MB engine on the heap before processing. Detached
traces contain aggregate/reference/left/right snapshots: the original 35
observer fields plus 12 declared pitch/history fields. This is not the complete
native observer3 schema. Node clocks are checked against the complete frame
range. Trace rows are observations; no formatting or benchmark clock is added
to the engine. Large curves and traces stay local, and DSP Lab removes scratch
audio after capture.

```sh
PYTHON=/private/tmp/voxshift-rolling100-spline-pin-env/bin/python
"$PYTHON" comparison/rolling100_guided_response.py prepare \
  --source /absolute/frozen077/native/project/src \
  --reference /absolute/frozen058/response-freeze \
  --output /absolute/new-guided-response-freeze
"$PYTHON" /absolute/new-guided-response-freeze/driver.py run \
  --freeze /absolute/new-guided-response-freeze/freeze.json \
  --output /absolute/new-guided-response-run
```

The original completed run is `/private/tmp/voxshift-rolling100-087/run001`.
Its probe inherited a metadata condition that reported an explicit gain
override only for ten CLI arguments. The eight scheduled-control captures used
thirteen arguments and therefore incorrectly reported this flag as false,
although accepted gain was exactly 1. A separate `freeze002` corrects only
that flag condition. Only the four affected pairs were captured again: all
eight complete output, stem and primary/node trace hashes remain exact, and
the corrected flags are true. Unaffected captures and all projections were
not repeated. Both source freezes and the original flag defect remain recorded.

Twelve artifact checks pass, including all node trace hashes and frame clocks,
the unchanged original calibration curves, raw stem contracts, immutable
dependencies and the eight-capture metadata supplement. Complete local records,
the supplemental script and verification are under
`/private/tmp/voxshift-rolling100-087`. No private vocals or reserved clips were
accessed, and no default, installation or device was changed.
