# Snapshot32 qualification: native exactness and A55 copy screen

**Keep as an isolated candidate; no CPU, deadline or production admission.**
The original copy is present in actual A55 full-consumer object code. The
proposal provides a distinct guarded copy reduction, so it is not rejected as
an optimizer no-op. No device execution, callback benchmark, host load, SDK
build, integration, publication, dependency change or private audio access ran.
All work is complete and idle at this checkpoint.

## Completed native scope

DSP Lab `cpp.compare_programs` compiled and ran the identical maintained-hook
fixture against source-bound owned copies. Frozen-original to proposal flag0
passed production/FZ0. Proposal flag0 to flag1 passed production and disabled
contraction, each with actual native ARM FZ0 and FZ1. All five comparisons emit
**135,992,400 exact bytes per variant** across 8k/44.1k/48k/96k/192k.

The trace includes every named public adaptive/crossing/evidence/YIN result
field, all eight candidate slots, complete published curves and endpoint
neighbors, exception masks, owner/result size and alignment, setup allocation
counts, and zero processing/reset allocation/free checks. Actual FZ selection,
caller FPCR/FPSR restoration and the maintained allocation positive control pass.
All rates cover crossing events, non-events, expiry and eight-candidate results.
Directed test-only access additionally covers shared reset/overflow, stale cached
clock and wrapper maximum-clock reset. This is not serialization of every
private owner field or whole-engine audio qualification.

Pre-execution fixture changes and the original proposed fixture are retained.
The candidate DSP header/patch had no change, and no compilation/runtime failure
required a retry. The actual outer tool process exited0. Detailed source,
compiler, header, build argv, executable/stream hashes and diagnostics are in
`native-receipt32.json`; successful child exits are enforced by the maintained
helper's `check=True`.

## Actual A55 code generation

All four object compilations and disassembly operations succeeded. The source
was the complete actual `VoxShift.cpp` consumer, with separately owned frozen30
source14 copies, the exact native-validated proposal header and the published30
installed59 include. The recorded30 SDK compiler command was reused with the
same 27 definitions, Zig0.13, Cortex-A55 and aarch64-linux-gnu.2.31 settings,
optimization, PIC/visibility/section options and framework include. Only output,
dependency-file and linker-only options were removed for object-only compilation;
the new flag and, separately, `-ffp-contract=off` were added explicitly.
No SDK builder or linker was invoked.

Both production and disabled-contraction recipes show the following:

| Static fact | Flag0 | Flag1 |
| --- | --- | --- |
| Crossing `push` call in adaptive tick | +0x78 | +0x78 |
| 840-byte `memcpy` call | unconditional +0x88 | guarded +0xf8 |
| YIN `push` call | +0x98 | +0x108 |
| Ordinary-path result stores replacing copy | original bulk copy | `strh` 2 bytes at +0xb4 and `str` 8 bytes at +0xb8 |
| Caller instructions in copy site, excluding libc body | 4 | 17 on admitted ordinary path |
| Complete adaptive tick instructions | 339 | 355 |
| Complete adaptive tick code bytes | 1,356 | 1,420 |
| Adaptive tick stack frame | 0xb0 | 0xb0 |
| Static stack-memory instructions in adaptive tick | 18 | 18 |
| Shared crossing push instructions | 331 | 331, byte-identical across flags |

Flag1 adds four conditional guard branches plus the ordinary bypass branch.
Evidence updates, first/reset/discontinuous clocks retain the full 840-byte
copy. The compiler therefore has not already eliminated the original copy,
and the ordinary path can avoid that bulk-copy call and array stores. The
extra caller instructions and branches can cost time; static store widths are
not measurements of cache/bus traffic. The libc copy body was not inspected or
instruction-counted. No throughput, speedup, miss recovery or deadline result
follows from this assembly screen.

`a55-codegen-receipt32.json` preserves actual argv, tool identities, successful
exits and object/disassembly hashes. `a55-codegen-analysis32.json` records the
static facts and consolidation lineage. The four `*-focus.txt` files retain
complete adaptive tick/reset and crossing push disassembly plus their relocation
tables, which identify the unresolved call targets. Original bulk textual dumps
were removed after exact focus extraction; their original hashes remain indexed.

## Remaining gates and source lineage

Before any performance experiment, root must authorize source-bound complete
engine production/off comparisons retaining full output and eight stems,
controls, stereo, reset, silence/tails and the existing acquisition/publication
clocks. The plugin/native SDK wrapper, functional/state/Link and original
numerical/spectral/pitch/bridge scopes remain to be qualified for source32.
Natural54 preservation, fresh device callback deadlines, response, listening,
physical monitoring and default promotion remain separate, ungranted claims.
There is no authorization here to begin those workloads.

The validated header, patch and native receipt remain unchanged. Root's
unsigned-clock comment concern is recorded only in REVIEW-NOTES32.md; any future
comment correction needs a successor source binding rather than relabeling this
tested identity.

## Cleanup

All owned native executables, exact stream dumps, temporary source copies, A55
objects and Zig build caches were removed by DSP Lab-owned workspace lifetimes.
Only maintained proposal/test source, small scalar/hash receipts, focused text
evidence and historical source revisions remain in this directory. No audio,
objects or executable binaries are retained. Frozen current30 source14 and the
installed59-header closure remain byte-identical to their original bindings.
