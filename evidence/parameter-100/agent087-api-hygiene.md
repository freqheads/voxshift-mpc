# Agent 087: focused API/framework hygiene audit

Scope: source/document review only; no host, build, tests, audio, private manifest,
runtime mutation or implementation changes. Role 87 in agent086 queue completed.

1. **P2 — Native observer rejection contract is too broad.**
   [NATIVE_API](../../docs/PARAMETER100_NATIVE_API.md#L108) says a wrong effect
   returns zero. The generated export in
   [parameter100_native.py](../../comparison/parameter100_native.py#L99) checks
   only null effect/object, then casts the object to VoxShift. A foreign nonnull
   effect is outside the valid contract and may cause undefined behavior.
   Document zero only for null effect/object and require the exact own-plugin
   suspended live instance. The Python observer adapter validates magic/UID and
   binary identity; it does not make the raw C export safe for arbitrary objects.

2. **P2 — C006 build-time lineage checking is overstated.**
   [NATIVE_API](../../docs/PARAMETER100_NATIVE_API.md#L25) promises that building
   verifies source/template/parent/helper records for all four modules.
   [C006 build_project](../../comparison/parameter100_native.py#L131) verifies
   generated source, manifest, generator and template; it does not recheck its
   recorded `parent_files` or `geometry_contract`. Support/pulse wrappers do
   check additional parent/helper/geometry records; grain-domain checks its
   explicit parent_files/geometry/helper list. Narrow the shared description to
   the actual per-generator verification list, or separately authorize a guard
   improvement. Do not silently rewrite historical generator hashes. Generated
   source checks still bind the actual compilation bytes.

3. **P2 — Custom build report destination can replace an existing file.**
   [NATIVE_API](../../docs/PARAMETER100_NATIVE_API.md#L29) states existing
   project/build destinations are rejected. The project and build-directory
   checks are real, but `build_project(..., report_path=...)` passes the custom
   destination directly to DSP Lab `write_json`. At the pinned runtime that
   helper explicitly atomically replaces the destination (`os.replace`, line
   66). Thus an existing custom report is not rejected. Document this exception
   and require a new caller-owned report path, or add an explicit pre-build
   destination guard in a separately authorized source change. Do not change
   DSP Lab's general atomic-report policy to address this consumer constraint.

Boundary review: these modules reuse DSP Lab hashing/JSON/runtime identity and
the existing SDK Builder; candidate generation, private ABI interpretation,
VoxShift controls and DSP policies stay local. No new duplicate generic host,
transport, compiler or workspace framework was identified in the focused read.
Documented r5 ratio/sample units, single-thread lifecycle and fallback limits
are explicit. This is not an exhaustive reset/source or native-execution audit.
No shared-runtime PR7 upgrade is assumed.

Verified file SHA256 links (reviewed bytes, before any parent fixes):

- [NATIVE_API](../../docs/PARAMETER100_NATIVE_API.md): `fc627c7007afccbff3acf48ce4f8caf5a768446a80cac2a1c980198a582908e8`
- [API](../../docs/PARAMETER100_API.md): `19b76b0b010379aa8694060d79c65ec90a362628d290145dee1ceed4f4085eb3`
- [RESULTS](../../docs/PARAMETER100_RESULTS.md): `1abac8ab3a67bec983b9a8c41b097d8bc5b0460566134c3eba2b3e9bc20ba1a8`
- [C006 source](../../comparison/parameter100_native.py): `a69806439db737c782cfa32abc06ad0eee08542c80d394a2cb9f545cbefca2ef`
- [runtime attestation](runtime-attestation.json): `0087cafda995d939fc8a23b38d8216e7450f07dcbe330c029eb53c6db311c4a7`
- Installed `dsp_lab/provenance.py`: `204ea53e5f69a214c022d1f48051c58108c34678778e9fb71fadfbd975a9f545`; installed distribution `direct_url.json` and attestation both identify [pin 63643e8](https://github.com/freqheads/dsp-lab/commit/63643e8aa908042e96864ad5cbc1815e4a34211c).

Method: direct source reads and SHA256 using the frozen interpreter with `-B`.
Observed behavior claims above follow source; no malformed-pointer or overwrite
experiment was executed. Existing reports and source files were preserved.
