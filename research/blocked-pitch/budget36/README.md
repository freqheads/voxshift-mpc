# Budget36 source and reproduction record

See the [result and limitations](../../../docs/ROLLING_BUDGET36.md) and
[retained evidence](../../../evidence/blocked-pitch/budget36/README.md).

- [Swarm](swarm/README.md): 100 distinct investigators, original sealed report
  hashes and a separately retained implementation follow-up.
- `pilot/`: consumer-specific build compositions, lifecycle/pilot adapters,
  original review history and the frozen selection policy implementation.
- `worker/`: VoxShift's detached analysis payload, epochs, sample-age policy,
  semantic checks, six-run component profile and analysis recipe.
- `inventory/`: four fixed read-only postmeasurement inventory commands through
  the existing verified MPC SDK transport.
- `consumer-exact/`, `grid-quality/`, `integration/`: exact resolver patch,
  changed-grid quality policy/results and published-package format recipes.

These are historical, source-bound research recipes. Recorded absolute paths
identify the original run; map them through the retention manifests when
auditing archived artifacts. Expired execution grants are evidence, not a new
device reservation or a command to rerun a capture. All original timing misses
and setup failures remain part of the result.

The complete composition uses the 28 definitions in
[qualification34/composition.json](../qualification34/composition.json).
The unmodified lifecycle probe is retained in
[practical35](../practical35/native/lifecycle35_probe.cpp); its source hash is
`1250dcab8aa20ff69b1c4be502b0ee3db8b9ced501ec08089951818a92e7512b`.
The original [fixture source](../practical35/native/practical35.py) supplies
generated float32 synthetic input. The timing pilot uses no private recordings.

Install the current full DSP Lab pin from the two requirements files before
building current code. Runtime bytes in this study come from published commit
`7c0f17a3e4654168d47b8e6eefb9916699415b96`; the separately frozen capture-tools
environment retains its own recorded pin. Generic worker/queue/tracker code and
generic qualification probes belong in DSP Lab and are not vendored here.
The default tracker schedule is unchanged; optional grid compositions are
experimental and have failed the preserved waveform policy.

Device archives contain exact text metadata/JSONL, ownership records and their
hashes. They contain no PCM. Raw output arrays were compared in owned temporary
workspaces and released after hashing. Retained output hashes support the
recorded comparisons; they are not an independent rerender of deleted audio.
Callback cost, release lateness, completion deadline, queue delay, pitch
acquisition and physical monitoring delay remain distinct quantities.
