# Runtime Live selects the adaptive engine

VoxShift 0.2.1 normal builds contain two engines. **Live off** runs fixed Studio
with 2,048 samples for every control setting, including dry Mix and Bypass.
**Live on** runs canonical common rolling with **zero fixed output buffering**,
including shifted Pitch/Formant, Quantize and Robot. This is an actual engine
selection, not a change to latency metadata while Studio keeps rendering.

Both engines are prepared for the same sample rate and mono/stereo layout
before audio processing. Only the selected engine ticks. At a changed Live
value, the next block resets the incoming prepared engine and makes a direct
timeline handoff. Switching during sound can click or interrupt an attack; no
crossfade mixes old delayed audio with current audio. Presets preserve Live.
Existing version 4 Live-on states now select rolling instead of their historical
neutral-only path; states without Live restore off. Parameter IDs and state
shapes remain unchanged.

Vendor `VxLt` API version 2 identifies this meaning. Its applied-engine query and
the native adapter's before/after-audio snapshots distinguish fixed Studio from
adaptive rolling. API version 1 historical captures retain their original
neutral-only meaning.

## Completed native checks

The checks below use actual compiled native wrappers/cores, not a mock renderer.
Production FP contraction and explicitly disabled contraction are separate
policies. Numerical comparisons use complete output without fitted gain,
alignment, normalization or favorable case exclusions.

| Check | Completed result |
| --- | --- |
| Shared runtime pin preservation | All three Studio formant profiles match exactly under both FP policies; 4,320,040 bytes per profile/policy. |
| Current native engine routing | 192 cases total, 96 per FP policy, across 44.1/48 kHz, mono/stereo, 12 static control cases and 1/37/128/511-frame block partitions. Studio, rolling and active-switch reset oracles match exactly. |
| Frozen Studio wrapper preservation | 48 Live-off cases per FP policy match the frozen pre-change wrapper exactly; 3,145,728 bytes per policy. |
| In-place handoffs | Two cases per FP policy, 96 blocks each, preserve exact output through the declared switches. |
| Controlled small-stack SDK lifecycle | An actual native SDK load/prepare/process/close case passes with a 256 KiB thread stack and 96 callbacks per FP policy. |
| Callback C++ allocation guard | No C++ allocation was observed during the declared guarded processing callbacks. |

The current routing cases also check accepted Live/API state, current and
legacy saved-state behavior, presets preserving Live and zero fixed queue
across their Live-on control settings. The stack test is a controlled host
case, not a measurement of MPC application loading or its actual stack.

The shared runtime pin is
`58b0d3df78611089b80d910fad3a3295360c69d2`. Its heap-staged interpolation
coefficient-bank and source-cache setup avoids those large automatic setup
temporaries. This setup correction is separate from pitch accuracy and callback
throughput.

## Format checks and retained setup failure

The first format attempt compiled the native, ARM32 and ARM64 plugin binaries.
JUCE configuration then failed before VST3 processing because its `juceaide`
preflight could not find the C++ `<algorithm>` header. That failed result and
its executed recipe remain in the local `formats01` archive. It is not called
a passing format cohort.

The subsequent `formats02` attempt used the corrected compiler/SDK header setup.
It rebuilt native and JUCE 8.0.12 VST3, passed the CTest adapter check, and passed
all six actual-host methods, including 81 static exported-VST3/native pairs,
latency, Live state, linked controls and mono negotiation. This attempt selected
native SDK output; ARM compile evidence belongs to the earlier recorded stage.
No MPC installation, restart or hardware audio capture occurred.

## Scope and remaining qualification

Zero fixed output buffering does not mean instantaneous pitch evidence or zero
physical monitoring delay. Canonical rolling analysis searches 65–1,000 Hz and
requires confirmed estimated source pitch at or above 110 Hz for correction.
Startup, lower source notes and uncertainty release toward current full-band
audio without adding a queue. This is not an audible-band filter or a bound on
the requested target note.

These route, preservation, allocation and format checks do not establish
tracking accuracy, pulse-free vocals, transformed-feature response, deadline
headroom under concurrent tracks or zero misses. All historical rolling quality
and CPU failures remain retained. The rejected Adaptive77/78 hypotheses are
not promoted by making the existing rolling engine available through Live.

The broad Python unit suite passes: 323 tests, including 42 declared skips.
The seven actual-host methods skipped by generic discovery are separate from
the six methods explicitly executed against the newly built VST3 above.

Two additional fresh native Live-on captures close steady-pitch nonvacuity.
With a 220 Hz source, Drive0, Mix100%, Formant0 and a fixed late-body analysis
window, Pitch−12 measures approximately109.99980 Hz and Pitch+12 measures
440.01987 Hz on both channels. Errors are below0.08 cents, within the fixed
25-cent criterion. Both complete outputs differ from dry, and both actual
before/after-audio snapshots select rolling with zero applied/reported queue.
This verifies those steady synthetic transforms; it does not measure pitch
acquisition, arbitrary-vocal accuracy or physical latency. No new listening
acceptance is claimed. The [public scalar summary](summary.json) retains the
separate outcomes and source/report identities.

## Local evidence and cleanup

### MPC skin/native CI contract closure

The initial hosted MPC jobs stopped at thirteen assertions requiring the old
native policy API version1. Current DSP correctly exposes API2. The active MPC
skin/native tests now strictly require API2 and its actual engine query, while
the exact old API1 class remains a non-discoverable, hash-bound source fixture.
State, quiescent selection, off-audio-thread latency notification, close/join,
control, block-partition and dry/Drive/Mix/Bypass checks are retained with the
new engine-selection semantics. No DSP source or numerical threshold changed.

A fresh local native artifact passes the complete60-test MPC skin/native suite,
with two explicit historical-reference skips. Its first local attempt passed
the native checks but found a stale generated asset inventory. Regenerating
from the unchanged committed skin generator resolved that inventory failure;
the failed attempt and original inventory remain in the local archive. The
pre-P100 version100 reference is explicitly outside current version201 Studio
preservation; the exact frozen pre-Live Studio comparison above remains valid.
See [the CI repair record](ci-contract-repair.json) for failed hosted job links,
source identities, local outcomes and cleanup checks.

The maintained source test entry point is
[`tests/test_live_engine_switch.py`](../../tests/test_live_engine_switch.py).
Its explicit execution records raw scalar evidence in a fresh local output
directory; normal discovery runs authored ABI controls only. See the
[validation API](../../docs/api/validation.md#live-engine-routing-checks).

| Local scalar record | SHA-256 |
| --- | --- |
| `runtime-pin-default.json` | `e140adf3d600a5f81e708f4bd15df6bbfc736138ea541aaa140097c5bf35fcf8` |
| `runtime-pin-fp-off.json` | `158dce9844e8b250ec5881d4049e7080fc8777a617be796041b3c72a5f53923f` |
| `../live-switch/native-routing01/result.json` | `dac2c2b07ddbea353327ea8023fc9fff56ee1deff9bee8224f43427564e76990` |
| `../live-switch/studio-wrapper-preservation01/result.json` | `c409d1531ff02ee5623aebbf5e02cecc3b0470359e5bf2e4b6026194efa782e1` |
| `../live-switch/native-routing02/result.json` | `a5cc697e8a7dd3a13b3b457de153fee33e297e50d43f5d0438976f4f17e0eb47` |
| `formats01/result.json`—failed setup retained | `a557a06238bb8c97283bc6f5e3a73adfd424cdb47ea8e94016f331811407681c` |
| `formats02/result.json` | `3cc0c283d533d551b7bcd85e813f6e92c678333c8606375b0b81e696bea388c1` |

These paths identify local archived scalar records, not downloadable media.
Each completed runtime workspace is recorded removed, including both format
attempts. Generated plugin bundles, native libraries and build scratch were
removed after scalar evidence was retained. Maintained source, dependency
environments, original inputs, failure logs and scalar records remain. No audio
recording or generated waveform is published in this report.
