# Separate development-six native44.1k diagnostic

`diagnostic42_splice.py` composes the unchanged Dropout42 probe, frozen source
closure, SDK transport/dependency proof and existing analysis primitives with
six already copied development inputs. The completed48k recipe, plans and
results remain unchanged. No media for reserved Splice07/08 is opened.

The primary fixture is Deep House controls with Mix100: Output−3dB,
Pitch−12st, Formant−3st, Link off, Transpose, Drive15%, Bypass off. All six
originals run with installed confirmed110-Hz policy and confirmed65-Hz policy;
`--include-gain2ms` adds a separate110-Hz/.002s model-gain diagnostic. The
ordinary installed model-gain time is .00035s. No setting is promoted by this
study. Wet100 makes the primary study bounded; other mixes/bypass are not
silently added after the plan is frozen.

Original stereo sources use their native44,100Hz. Their RIFF PCM24 headers
take precedence over their.flac filenames. DSP Lab's maintained `read_stereo`
performs the declared integer full-scale conversion; the ABI input is Float32.
There is no resampling, peak/RMS normalization, trimming, channel mixing,
preroll, drain or output queue. The unchanged probe requires whole128-frame
input, so declared end-zero framing is necessary:

| Generic source | Original frames | Framing zeros | Transport frames |
| --- | ---: | ---: | ---: |
| splice-01 | 793800 | 56 | 793856 |
| splice-02 | 347016 | 120 | 347136 |
| splice-03 | 83713 | 127 | 83840 |
| splice-04 | 672000 | 0 | 672000 |
| splice-05 | 622588 | 4 | 622592 |
| splice-06 | 1282909 | 35 | 1282944 |

Fresh actual SDK and direct-engine processes receive the same complete padded
input. Accepted SDK normalized controls feed the engine, using the unchanged
probe's actual SDK mappings and callback FP/reset policy. Require full padded
TRACE0/TRACE1 bit equality for every variant and full padded actual SDK/default
engine equality at44.1k before interpreting any trace. A mismatch blocks
interpretation; no gain/delay fitting or changed tolerance is permitted.

Only the original prefix contributes primary audio/trace summaries. Framing
suffix output and route events are reported separately, not silently discarded
from the exact bridge. This sample framing is not claimed as audio latency.
All complete source material and all original silent/unvoiced sections remain
in the primary prefix. The maximum trace is about934MB; cases/variants run
serially and each trace/audio workspace is removed after its aggregate report.

The private reference is the exact previously completed development-six input
YIN record, SHA-256
`a528e6a2a39c9d17eb9d22122e521f6d479be2de44c3ef0819917a30efeb5753`.
Its17,152 complete80ms supports use441-frame hops and1764-frame centers;
its10 final fragments are explicitly inconclusive and never joined as full
windows. Compare valid reference classifications at exact centers and over
their original half-open support, with online availability masks and separate
channel aggregates. No delay fitting, sample interpolation or bridging of
inconclusive gaps is performed. The retrospective raw-input classifier is not
ground truth or a replica of the causal filtered tracker. Overlapping supports
are correlated; no absence of a change marker establishes stationarity.

Reports retain generic IDs, hashes, aggregate cents/route/gain/stem statistics
and concise failure evidence. Original filenames stay in the existing private
acquisition manifest. Private pitch/frame rows, dense traces and audio remain
local and are not copied into repository evidence. Root-owned originals, SDK
artifacts and the active private reference are never deleted by this recipe.

Prepare creates a reviewable plan and decodes only the authorized six local
originals. Build and run need separate root grants bound to the exact plan and
source hashes, using the established Dropout42 grant schema. No hardware,
device write/restart, CPU deadline or listening acceptance follows from these
offline results. These inputs are representatives; the user's actual project
clip has not been identified.
