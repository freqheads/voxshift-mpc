# F400 acquisition and audit snapshots

These are exact copies of the plugin-specific programs used in this experiment.
[`snapshots.json`](snapshots.json) binds each copy to its acquisition path and
SHA-256. They compose the SDK and pinned DSP Lab mechanisms; they do not replace
the shared host, audio transport, signal/metric or listening implementations.

Use [`comparison/formant400.py`](../../../comparison/formant400.py),
[`formant400_adaptive.py`](../../../comparison/formant400_adaptive.py) and
[`formant400_capture.py`](../../../comparison/formant400_capture.py) as the
maintained interfaces. Their [development](../../../docs/FORMANT400_API.md) and
[capture](../../../docs/FORMANT400_CAPTURE_API.md) API documentation describes
arguments, control units, source/build linkage, output ownership and failures.

| Directory | Acquired policy and verification |
| --- | --- |
| `agent087` | Declared subset, coherent harmonic projections and phase contrasts; twelve behavioral checks |
| `agent089` | Neutral/dry/bypass mapping, raw/fixed latency, exact B088 preservation and repeats |
| `agent090` | Own-plugin ABI/state compatibility and strict invalid-control/malformed-state cases; metadata-reader amendment |
| `agent091` | Swap/mono/isolation routing, acquisition independence, raw silence and exact identity audit |
| `agent092` | Same-instance transitions, silence recovery, mains reset, chunk restore and repeats |
| `agent093` | Five-rate/five-block matrix, worker resource observations and independent scalar audit |
| `agent094` | Declared level/onset/tail signals, exact repeat/readback checks and descriptive windows |
| `agent096` | Independent frozen-validation metric/readback/file audit and privacy-safe scalar export |
| `agent097` | Eight-case/four-trial blind policy using DSP Lab's existing `prepare_abx` |

These snapshots intentionally preserve acquisition-time absolute paths and
failure/history handling. They require the matching retained local artifacts,
exact binary/source identities, original environment and their declared CLI
arguments; running a renamed copy alone cannot reconstruct a local campaign.
The source code contains no commercial binaries, recordings, private source
maps or blind answer keys. Actual audio and private manifests remain outside Git.

Audio transport is finite interleaved stereo float32; rates are Hz and blocks
are frames. Physical formant values are semitones, levels are dBFS or full-scale
amplitude as explicitly named, and phase scores are radians. No per-case gain,
delay, polarity or phase fitting is part of these snapshots. Their predeclared
strict property failures remain failures even when inherited from comparators.

Public scalar reports in the parent directory contain results and provenance.
They distinguish successful execution, functional compatibility, strict safety,
reference fidelity and listening acceptance. No listener responses or MPC
qualification are supplied by this code archive.
