# C007 support candidate API

This optional own-source candidate is separate from production and C006-r2.
It has compile/analytic evidence only; see the prospective checks and limits in
`evidence/parameter-100/agent007-adaptive-support.md` before hosting it.

Use the pinned interpreter without modifying its environment:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B \
  comparison/parameter100_support.py \
  --project /private/tmp/voxshift-p100-models/C007-new/project \
  --build --report /private/tmp/C007-new-build.json
```

Every output project must be new. The command compiles through the existing
SDK Builder and does not host a plugin, render audio or install anything.

`generate_project(output, *, parent_report=PARENT_REPORT) -> dict` derives a new
SDK project from the exact attested C006-r2 source report. It requires the
published DSP Lab commit, verifies parent source/binary/manifest/framework and
helper hashes, and copies C006's entry and legacy engine unchanged. It replaces
only the engine header with `Parameter100AdaptiveEngine.h`, then writes a
complete current model provenance. Filesystem paths accept strings or `Path`.
It raises `FileExistsError` for existing outputs and `ValueError` for wrong
parent, dependency pin or changed provenance inputs. Partial filesystem output
is retained if creation fails; the caller owns its directory and cleanup.

`build_project(project, report_path=None) -> dict` verifies the full C007 parent
chain, calls the unchanged C006 SDK build helper and preserves its exact SDK
arguments, compiler argv, source/framework identities and binary hash. It adds
the C007 generator/template/helper and parent derivation identities. It rejects
an existing build directory and changed hashes. Default report destination is
`project/build-provenance.json`; a supplied report path is caller-owned. Compiler
output remains in `project/build.log`, including failures. No host lifecycle
is started by either function.

The normal eleven-parameter plugin ABI is unchanged. Prepared algorithm delay
is `max(2048,ceil(4096*sample_rate/48000))` samples. The private
`voxshift_p100_observer(effect,destination,bytes)` export is inherited from the
C006 entry and returns the complete observation size; it copies at most the
supplied byte capacity. Query only a live suspended instance after processing
has stopped and before close. The caller owns the destination storage. Null
destination or zero capacity queries required size. The structure is native
C++ layout, not a portable serialized format; inspect `version` and `bytes`.

C007 observer v2 preserves the v1 field prefix and appends per-channel arrays:

| Field | Units / meaning |
| --- | --- |
| `finalizedGrains` | Count of grains whose next accepted same-generation center finalized support |
| `pendingGrainVisits` | Per-grain render-loop visits inside maximum potential support while pending; not unique output samples |
| `lateFinalizations` | Rejected updates arriving after the first possible left-edge use |
| `supportBoundFailures` | Rejected nonfinite/nonpositive/out-of-bound local support or neighbor gap |
| `pendingGrains` | Snapshot of currently retained pending grains, including old generations awaiting safe pruning |
| `minimumFinalSupport`, `maximumFinalSupport` | Actual immutable finalized half-support extrema, samples |
| `maximumSynthesisGap` | Largest attempted adjacent same-generation accepted-grain center gap, samples |
| `minimumFinalizationLead` | Smallest `(left edge)-(current output cursor)` at an attempted finalization, samples |

Counters/extrema reset with the engine. Empty minima retain their documented
initial sentinel `1e30`; do not interpret that as measured data. The inherited
`halfSupport` field now gives the maximum possible support `2*sr/65+1`, while
the new support extrema describe finalized grains. The inherited input/source
clocks and delay use samples at the prepared rate. Querying is unsynchronized;
concurrent processing and querying is unsupported. No observation counter has
yet been qualified against executed native behavior.

Geometry reproduction uses synthetic numbers only:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B \
  evidence/parameter-100/agent007_geometry.py \
  --output /private/tmp/C007-new-geometry.json
```

DSP Lab supplies provenance and the SDK supplies builds. This module adds no
parallel host, transport, signal, archive, browser, installation or reusable
measurement mechanism.
