# Rolling100 vocal partition readiness

The new [v2 vocal policy](../tests/fixtures/rolling100-vocal-policy.json) freezes
eight development clips for new candidate tuning. It does not authorize audio
decoding or capture. The old [v1 policy](../tests/fixtures/realtime-natural-policy.json),
its ten-clip/90-case default and historical reports remain unchanged.

| Named partition | Exact IDs in original acquisition order | Grid cases |
| --- | --- | --- |
| `development` | `splice-01` through `splice-06`, `existing-vocal-0`, `existing-vocal-1` | 72 |
| `reserved` | `splice-07`, `splice-08` | 18 |
| `all10` | `splice-01` through `splice-08`, `existing-vocal-0`, `existing-vocal-1` | 90 |

All ten clips were exposed in the old R4 baseline. The two reserved clips are
reserved only prospectively for **new candidate** tuning and validation; they
are not a wholly unseen corpus. Development changes must use the eight-clip
partition until the coordinator separately opens the reserved partition.

Every preparation first requires all ten canonical manifest IDs in their
original order and validates every record's existing scalar acquisition
metadata, including reserved records. Only then does it select the exact named
subset. A missing clip, extra clip, reordered IDs, arbitrary subset or unknown
partition is an error. Preparation never resolves, hashes or decodes the vocal
paths. It records all ten scalar identities plus the selected partition.

Each v2 policy must explicitly declare both `partition` and `cohort_ids`.
`--partition` is an optional declaration check; it never changes the policy's
IDs. The checked-in v2 policy declares `development`. A future reserved or
all-ten run requires a separately reviewed v2 policy with its exact named list
and a new freeze, rather than editing an existing freeze or historical policy.

The nine pitch/formant settings remain the Cartesian grid `[-12, 0, 12]` in
semitones. All eight controls are explicit, with the existing coupled-control
and final read-all protocol. Transport retains each full native-rate stereo
clip at its original level, block size 128, program 0, a fresh worker per case,
100 ms silent preroll and a 1 s zero tail. There is no crop, resampling, channel
mixing, normalization, fitted delay, fitted gain or fitted polarity. V2 expects
zero output-queue samples; queue latency does not qualify transformed response,
acquisition, listening or hardware behavior.

Before any audio path is opened, preparation checks the reviewed actual-native
build schema, DSP class, expected latency, installed immutable DSP Lab identity,
binary hash and engine source hash. Capture repeats frozen policy, acquisition,
adapter, build, binary and runtime checks before opening each selected clip and
before each case. It selects originals by the frozen IDs before resolving or
hashing paths, so a development run never opens reserved inputs. Expected report
counts come from the frozen named partition. Reports retain the partition IDs
and all-ten prior-exposure disclosure.

After the later synthetic review and explicit coordinator gate, preparation
uses the existing adapter; no separate host or renderer is introduced:

```sh
python comparison/realtime_vocals.py prepare \
  --manifest /absolute/path/to/clip-manifest.json \
  --build /absolute/path/to/reviewed-build.json \
  --policy tests/fixtures/rolling100-vocal-policy.json \
  --partition development --latency-samples 0 \
  --output /private/tmp/new-rolling100-vocal-freeze
```

The coordinator's later ready flag must contain `ready: true`, the exact
`engine_source_sha256`, `freeze_sha256`, `partition` and ordered `cohort_ids`
from that reviewed freeze. The existing `capture` command consumes this flag.
A matching flag is an execution gate, not an audio-quality verdict. Do not
create it during readiness work. Preserve every attempted failure and keep
private source/rendered audio local; only scalar provenance may enter Git.
