# Agent051 Robot fixed-note study

The actual licensed run retained all 70 outputs:30 native, 30 reference, and10 explicit fresh impulse/silence repeats. No unavailable state, retry, overwrite, disposal, or auxiliary render occurred. All 35 readbacks per processor passed. C011-tracker and Little AlterBoy 5.5.4.18982 were captured through unchanged `parameter100.capture_baseline`, following unchanged `make_plan`; no production, core, runtime, install, or commit change was made.

The derived prospective protocol uses Mode 2, Pitch−12/0/+12, Link 0 and other defaults at 48 kHz/block 128/program 0. Five original harmonic-envelope recipes use 65/110/220/440/880 Hz, 2 seconds, −18 dBFS before 10 ms fades, 156000 total frames. Unchanged BURST and all four anonymous development anchors occur in every state, with original bodies/levels. Original protocol-v2 remains immutable. No held-out access occurred.

The unchanged family policy resolves 10 of 15 native and 14 of 15 reference left-channel steady cases. Every resolved case meets the original 20 cent target budget. Unresolved cases cannot pass.

| Processor | Pitch | Resolved/5 | Maximum absolute target error | Source spread among resolved families |
|---|---:|---:|---:|---:|
| Native | −12 |4|1.813cent|1.792cent|
| Native |0|4|1.826cent|1.823cent|
| Native |+12|2|1.770cent|0.490cent|
| Reference |−12|5|2.828cent|5.635cent|
| Reference |0|5|2.839cent|4.760cent|
| Reference |+12|4|5.782cent|7.993cent|

Targets are130.81278265/261.62556530/523.25113060Hz (MIDI 48/60/72, A440). At Pitch 0, native supported intercepts lie−1.826to−0.003cent from MIDI 60 across 110..880 Hz; 65 Hz remains ambiguous. Reference intercepts span−1.921to+2.839cent across all five sources. These observations support the fixed-note law on the resolved subsets; they do not establish complete source invariance. Ten jointly resolved pairs differ by at most2.319cent native-minus-reference magnitude.

Native 65 Hz remains multiple-family unresolved at−12and0, and insufficient/off-grid at+12. Native 110 and 220 Hz at+12 remain missing-fundamental unresolved. Reference 65 Hz/+12 has no voiced periodicity. Both timing views retain the same unresolved roster. Every alternative and target-grid witness remains local; target proximity never selects a family.

One neutral impulse offset is applied once per processor: native 2048 frames, reference 2419 frames; reported latency 2048/2417. Raw timing and all impulse contexts remain retained. Native silence is exactly zero; reference full-record silence peak 0.00615046 includes startup. No pad or synthesized noise was introduced. Native voiced shift is clamped to±36 semitones, with tracker/voicing limits and unvoiced Pitch fallback. Exact 65 Hz/+12 requires 36.1079 semitones; the theoretical clamp gives 520 Hz (−10.7903cent), without changing the 20 cent budget.

Full core features were independently recomputed during capture; this analysis rechecked referenced hashes/readbacks and independently reread/recomputed every steady pair. Full observations and every YIN/grid alternative are preserved privately; the compact public JSON only removes duplicated detailed fields. Acquisition, gaps, release/reacquisition and full natural analyses are deferred across the 15 remaining pairs. No listening or sonic-equivalence verdict is made.

Bound plan SHA:`f2e18f5d33e155daf80f2d4e7a5b8d7ba9e8664f4178bb2f61344bb9b832579e`.
Capture report:`/private/tmp/voxshift-p100-runs/agent051-robot-001/report.json`, SHA:`b42752b49b0ec2ffcd3a4b8f5d801d5cae309c75c365fa3153cc7c07d331b659`.
Public observations SHA:`7e72451cb1b47ac956bf97ab2db7644d3e9e36e55975fef5db96dcaf8850fde9`.
All exact source/build/runtime/input digests and prospective guards are in `agent051-preparation.json`; original private full observations SHA:`c2ab920b387e99ee2ff89ebca66eedcbebfff18e05bcc28b7e79a22d16fac06e`, full family diagnostics SHA:`6e16694c318e2c8ada6394cc3224997b97fdb39688261744bda285c63954713d`.

Reproduce interpretation without hosting using `agent051_analyze.py --plan <bound-plan> --plan-sha <above> --report <above-report> --report-sha <above> --output <new-json>`. The pinned interpreter is `/private/tmp/voxshift-main-pin-verify-env/bin/python -B`. `agent051_compact.py` records the public whitelist transformation. All 70 WAVs remain local; current shared capture storage 1,491,197,022 bytes, free 4,969,304,064 bytes.
