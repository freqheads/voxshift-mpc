# C010-r2 compiled source and estimate-domain correction

C010-r2 is a separate compiled revision in the C010 family. The query build is `/private/tmp/voxshift-p100-models/C010-r2/project`; its source-identical query-off sibling is `project-exportoff`. Both were built with the unchanged SDK Builder integration and the pinned published DSP Lab interpreter. Neither library has been loaded, no engine tick has run, and no audio has been generated or decoded. Existing artifact bytes were hashed only to verify preservation.

The new generator is `comparison/parameter100_grain_domain.py` and the separate template is `comparison/native_templates/Parameter100QualifiedPulseEngine.h`. Original C006, C007 and C010 sources, templates, plans, reports, builds and retained C010 artifacts remain unchanged: 260 protected files passed byte-hash checks before and after verification. The private preservation inventory stays outside the repository; this report publishes no PCM hashes. All 3,478 pinned runtime files also passed checks before and after source/ABI verification.

The only executable source changes from original C010 are the original Legacy Tracker maximum lag becoming `min(250,ceil(sr/(decimation*65))+1)`, Robot MIDI 72 becoming 60, and the grain accepted-estimate bounds/default geometry becoming 60–1100 Hz. The patched Legacy source is byte-identical to the current source-attested C011 production source after the required Engine-to-LegacyEngine class rename. The C010 entry and manifest are byte-identical. A token comparison proves all remaining pulse-engine code unchanged.

The internal accepted estimate margin of 60–1100 Hz does not assert detection of true source frequencies in that range. The target fixture evidence range remains 65–1000 Hz. The Tracker search target is still 65 Hz. Original C010 H250 pilots establish the previously reported localized pulse behavior only for that original build; their audio and findings were not pooled with C010-r2. The H65 rejection and H1000 estimate excursions from agent011 motivate this explicit estimate margin but do not qualify C010-r2 audio.

The physical law remains immutable `S=T/F`, birth gain `F/P`, independent analysis/synthesis clocks, unit-rate delayed source cursor, and qualified literal-zero pulse gaps without normalization or fallback fill. Window, interpolation, phase, startup, neutral behavior, controls and support policy were not tuned. Transpose, Link off and P/F in [0.5,2] remain the declared pulse domain.

The observer struct is source-byte-identical to C010. A newly compiled sizeof/alignof/offsetof-only executable confirms native ABI version 3, 800 bytes, all field offsets/sizes, AEffect layout and Python adapter equality. It neither instantiates the Engine nor loads the plugin. Query-on/off sources and manifests are byte-identical, with only `P100_OBSERVER_EXPORT=1/0` differing; native audio equivalence remains unmeasured.

For every real prepared sample rate in 8–192 kHz, use Tmax=sr/60, half-support ≤2*Tmax, anchor age ≤Tmax+1, and |q−t|≤2*Tmax+1. The unchanged D=max(2048,ceil(2048*sr/48000)) leaves at least 443 samples beyond the conservative support/scheduling guard. Required history is at most 14,598 of 32,768 slots. The persistent-generation grain bound is at most 641 of 1,024 slots. The analysis epoch search needs the predecessor of a current-tick synthesis center; at most one newer epoch can follow that center, so the 512-entry queue retains what is needed. No full-history epoch-retention claim is made.

| Rate | D | Max half-support | Max anchor age | Required history | Persistent grain bound |
| --- | --- | --- | --- | --- | --- |
| 8000 | 2048 | 266.667 | 134.333 | 2321 | 641 |
| 44100 | 2048 | 1470.000 | 736.000 | 3524 | 180 |
| 48000 | 2048 | 1600.000 | 801.000 | 3654 | 172 |
| 96000 | 4096 | 3200.000 | 1601.000 | 7302 | 172 |
| 192000 | 8192 | 6400.000 | 3201.000 | 14598 | 172 |

The continuous-rate proof is recorded in `agent023-geometry.json`, independently cross-checked over 184,001 integer rates and 2,625 mathematical interpolation-stencil corner coordinates. The four-sample guard and four-entry queue padding cover retained comparison tolerances. Arbitrarily rapid externally forced generation toggles can add too many retained seed grains; the persistent-generation capacity proof does not qualify that workload. This limitation and the original visible capacity counter remain unchanged.

`agent023-prospective-plan.json` proposes six paired native captures at 48 kHz only: the three unchanged H250 pilot settings, H65 P−12/F−12, H1000 neutral, and H250 P−12/F+12 to exercise an intended zero-support interval. It names 12 outputs, exact controls/frames/windows, once-only ordering, stop conditions and retention/storage limits. It is a proposal, has not executed, and requires root approval of its exact hash before any hosting or audio. No execution driver was created.

Build/layout/geometric safety is separate from native output correctness, pitch/formant measurements, frequency detection, aliasing, headroom, listening, reference fidelity, resource and hardware acceptance. No new vendor, private, natural or held-out input was accessed; no production/runtime/core file, installed artifact or repository history was changed.
