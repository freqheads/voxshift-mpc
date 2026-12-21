# F400 frozen finalist ABI and state gate

S003, S007 and R067 pass the actual native ABI, parameter names/order/units,
32 finite readbacks, 14 preset routes, edited-state byte-exact same/cross-instance
roundtrip, next-block DSP reset, legacy v1/v2 state and unknown-ID compatibility.
Both exact comparator binaries pass the same compatibility checks.

Strict invalid-control and malformed-state safety **fail for all five binaries**.
Every finalist has the same declared failure signatures as both original and
B088 across all 79 control/state comparison cases. Inheritance preserves the
failures; it does not turn the strict gate into a pass.

| Binary | Compatibility | Cases completed | Invalid-control failures | Strict state failures | Identity unchanged |
|---|---|---:|---:|---:|---|
| original | Pass | 80/80 | 10/55 | 16/23 | Yes |
| B088 | Pass | 80/80 | 10/55 | 16/23 | Yes |
| S003 | Pass | 80/80 | 10/55 | 16/23 | Yes |
| S007 | Pass | 80/80 | 10/55 | 16/23 | Yes |
| R067 | Pass | 80/80 | 10/55 | 16/23 | Yes |

NaN controls produce nonfinite readback on indices 0–9. Output, Drive and Mix
also produce nonfinite original audio and zero-input tails. Meter readbacks
become finite after processing; program0 correction and explicit state restore
recover finite audio in this scope. These recovery stages do not replace the
failed original results. All 44 Inf/finite-out-of-range cases per binary clamp
correctly and remain finite; NaN Preset selects a finite program.

Four late-truncation/count state cases reject after partial parameter mutation;
four missing/truncated-extra/unknown-version cases accept; all eight NaN state
payloads accept. NaN Output/Drive/Mix state payloads produce nonfinite audio.
All malformed-state outcomes, changed parameters, nonfinite counts and raw
output hashes are retained in the scalar JSON and full local case records.

Before any final native case, the metadata reader was corrected because F400
build.json records omit the older source_sha256 field. The original script and
plan are preserved exactly. The corrected reader requires the sealed complete
plugin.json/src inventory, build arguments, definitions, compiler and binary
linkage; historical comparators retain their captured source maps. All native,
stimulus and case functions remain AST-identical, with no criteria change.
The amendment and all five identity preflights precede execution.

The final aggregate executed exactly once: 400/400 fresh-process cases, zero
crashes, timeouts, exceptions, retries or nonempty stderr records. Both comparator
runs are the declared shared final aggregate reference checks; the earlier
comparator-only preflight remains separately preserved. Exit2 is the predeclared
strict-gate failure status. Source/build/archive/binary/runtime/helper identities
are retained, and all checked files remained unchanged.

Scope: 48 kHz, block128; deterministic seed89 stereo Gaussian noise, 12,288
frames at standard deviation0.1, 4,096 zero-tail frames, plus state zero blocks.
No audio files, fitting, normalization, trimming, latency compensation, private
F400 access, vendor access, reference capture, source changes, installation,
merge or publication. This functional result provides no fidelity, listening,
hardware or deployment approval.

Frozen seal SHA-256: `f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f`.
Full local report SHA-256: `1e1efc381119c566a04a001337eb26ecb494e2ad742f7f316940347160022079`.
