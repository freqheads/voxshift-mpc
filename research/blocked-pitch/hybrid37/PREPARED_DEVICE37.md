# Prepared-input SDK diagnostic

**Completed: both roles fail the unchanged callback gate.** All five cases,
both roles and their independent own-oracle/paced captures were validated:
twenty captures, ten own pairs, and exact unfitted cross-role output/control/FP
checks before performance scoring. Reference37 has 218 wall-cost misses and a
6.420928 ms maximum; prepared37 has 530 misses and a 6.239799 ms maximum across
64,777 cold-inclusive paced callbacks per role. No core, startup or silence
group is removed from admission, and unequal CPU placement prevents a causal
speedup claim.

The [retained findings](../../../evidence/blocked-pitch/hybrid37/prepared-device37/README.md)
and [offline attribution](../../../evidence/blocked-pitch/hybrid37/prepared-device37/REPORT.md)
explain the measured failure. The verified
[lossless archive manifest](../../../evidence/blocked-pitch/hybrid37/prepared-device37/retention.json)
retains all 259,108 scalar rows from all twenty metadata streams, along with
exact capture records, source recipes and compiler/dependency provenance.
Private cross-chat release records are excluded from public evidence and kept
only under ignored measurements. The duplicate completed capture/analysis
roots and disposable probe binary have been removed; shared worktrees,
consumer builds, environments and release/rollback packages were preserved.

This is an offline-prepared comparison of **reference37** and **prepared37**.
Both use the same explicit experimental shared header, current effective plugin
source, 28 definitions and A55 compiler recipe. The sole active source change is
`fullRange_.prepare(y)` versus `fullRange_.prepareWithPreparedInputs(y)`.
Their seventeen-case Mac SDK preservation/build receipts are prerequisites,
not hardware timing results. The inactive `HybridVoiceTracker.h` may differ
only when both actual dependency files establish that it was not compiled.
There is no analysis worker in these two binaries.

The four original Budget36 cases and hashes remain unchanged: 220 Hz and
110.5 Hz, each continuous twenty seconds and two seconds of sound / sixty
seconds of silence / two seconds of sound. These retain **57,886 paced
callbacks per role**. A prospectively added `supplementary-65-continuous20`
uses the same source function, controls and 882,048-frame envelope as the first
continuous case, with `hz=65`; its input hash is frozen by the genuine tools
environment before device execution. It adds 6,891 callbacks per role.
All five cases require both roles' independent unpaced/paced pairs: ten cells,
twenty captures, and 64,777 paced callbacks per role. Every startup, silence
and re-entry callback remains included.

Run the offline preparation using the original transport interpreter:

```sh
/private/tmp/voxshift-practical35-tools-env/bin/python -I -B \
  research/blocked-pitch/hybrid37/prepare_prepared_device37.py
/private/tmp/voxshift-practical35-tools-env/bin/python -I -B \
  research/blocked-pitch/hybrid37/prepared_device37.py check
```

Preparation creates the new owned root
`/private/tmp/voxshift-hybrid37/prepared-device37`. It rebuilds the original
probe source into this root using the original A55/7d tools recipe, changing
only the output and dependency-file paths; it never writes the old root.
The new `pilot-prepare36.json` filename is a controller compatibility filename
containing an explicitly **new derived preparation**, with genuine inherited
`source_origins.tools_binding`, `source_origins.source_policy35` and SDK-file
bindings. It does not copy historical readiness or role-count claims.
The compiled plugins use 8ab plus the explicitly bound development header;
the transport/probe environment remains 7d. Both domains are recorded separately.

`prepared_device37.py` imports the retained
`research/blocked-pitch/budget36/pilot/device36.py` unchanged and sets only
`module.ROOT` to the new owned root. The guard differs from the retained guard
only in its exact two library filenames. Its practical36 remote-directory
prefix, exact PID/start-time/path checks, cancellation and cleanup remain
unchanged. The existing controller creates a fresh remote directory; no old
measurement directory is reused. SDK34 is fixture/transport provenance only.

The root coordinator alone obtains fresh owner ACKs, announces START/END and
creates the release. The release must satisfy every inherited field, with
`adapter_sha256` identifying the **unchanged controller**, and additionally:

- `prepared_adapter_sha256`: the new wrapper's frozen SHA-256;
- `controller_ROOT_override`: the exact new owned root above;
- `scope`: `voxshift-prepared37-two-role-five-case-sdk-diagnostic`;
- `owner_ACK_records`: three distinct thread IDs, each with `ready: true`,
  the exact ACK `message`, and `received_unix` within 900 seconds before release;
- finite `created_unix` / `expires_unix`, at most 900 seconds apart.

No release is created by these scripts. Only after review, all fresh ACKs and
an explicit root release may the root coordinator invoke `run --release FILE`.
The controller's original expiry, no-retry, tool, host-key and source checks
remain active. Its original metadata buffering means rows may be unavailable
after a hard failure; the root must acknowledge this in the inherited release.

After all captures and owned remote cleanup, the offline evaluator revalidates
the unchanged observer and every complete row stream. All four outputs per
case (two roles, unpaced/paced) must have equal full-output SHA-256 hashes and
exact control/FP snapshots before any performance eligibility is evaluated.
The gate remains zero callback-cost misses and maximum cost at most 80% of
128/44,100: 2.321995465 ms. Capture and summary completion must also remain
inside the root's released window. Endpoint CPU IDs and migration remain
visible; unequal placement prevents attributing a causal speedup.

This finite standalone SDK diagnostic cannot qualify the complete workload,
installed MPC audio scheduler, sound/listening, physical monitoring delay,
defaults or deployment. Generated PCM is disposable; complete callback metadata,
hashes and failure/cleanup records now survive in the lossless archive linked
above. The historical commands and absolute path bindings describe this
completed execution; no rerun or device action is implied.
