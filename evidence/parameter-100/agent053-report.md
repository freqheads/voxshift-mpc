# Agent053 actual Robot Pitch0 natural evidence

Natural source invariance remains unestablished: only 2/384 fixed-neutral output pairs have joint present-fundamental support, and only one also has a confirmed source fundamental.

All four original anonymous development materials remain at their original levels. All 96 original 4096-frame windows at 960-frame hops per material were retained in raw and fixed-neutral views. No render or source/runtime change occurred.

| Material | Source voiced/resolved of96 | Native fixed resolved / within20c | Reference fixed resolved / within20c | Joint fixed |
|---|---:|---:|---:|---:|---:|
| D001 | 68/7 | 2/1 | 1/1 | 0 |
| D002 | 3/1 | 2/2 | 1/1 | 1 |
| D003 | 41/2 | 5/5 | 4/4 | 1 |
| D004 | 71/2 | 11/8 | 2/2 | 0 |

Independently resolved source f0 spans 203.233–232.702Hz (D001), 491.265Hz (D002), 401.694–449.517Hz (D003), and 387.281–439.808Hz (D004). Total source coverage is 183/384 YIN-voiced and 12/384 family-resolved: 201 unvoiced, 69 insufficient/off-grid, 93 multiple-family and 9 missing-H1 frames remain unresolved. D002 retains all 96 frames, including 79 below the original RMS floor and 14 additional no-threshold-minimum frames. Its 95 source-unconfirmed frames remain in every output count.

“Within20c” is a descriptive count among independently resolved output families against MIDI60 (261.625565301Hz); every unresolved frame remains outside that count. The original stationary 20cent screen does not create a natural dynamic pass/fail rule.

Native fixed-neutral: 20/384 present-fundamental frames; statuses {"supported_present_fundamental": 20, "unresolved_insufficient_or_offgrid_evidence": 105, "unresolved_multiple_primitive_families": 32, "unresolved_no_voiced_periodicity": 227}. Supported target errors span -42.017335086874816 to 24.867706281466468c (median -5.334929347648533c).
Reference fixed-neutral: 8/384 present-fundamental frames; statuses {"supported_present_fundamental": 8, "unresolved_insufficient_or_offgrid_evidence": 5, "unresolved_missing_fundamental": 1, "unresolved_multiple_primitive_families": 124, "unresolved_no_voiced_periodicity": 246}. Supported target errors span -16.114819544486053 to 11.134460366330176c (median 1.5662953798172305c).

Joint fixed-neutral support: 2/384. Native-minus-reference cents, only where both fundamentals are independently supported: {"count": 2, "maximum": 15.282858964239104, "median": 9.722374952247742, "minimum": 4.161890940256381}.

Among the 12 source-confirmed frames, native resolves one output and reference three; one is jointly supported (+4.162c). The other joint output frame remains source-unconfirmed. Raw timing resolves 21 native and 9 reference frames, with one joint comparison (+10.957c). These sparse subsets do not support a universal input-invariance claim.

Native silence is exactly zero. Reference full-silence peak/startup peak is 0.006150463, RMS0.001074390 and DC−0.000343463 per channel; tail peak is 0.000001778. No startup samples or source levels were corrected.

Quiet D002 and every source-unconfirmed frame remain explicit. Missing or weak H1, multiple primitive families, off-grid evidence and no voiced periodicity remain distinct observations. They are neither DSP failures nor forced target notes. Source range/voicing coverage, all individual missing counts, both output views, raw stereo RMS/DC/peaks, silence/startup and source-confirmed/unconfirmed subsets are in the scalar JSON; every frame and all YIN/grid alternatives are bound by the local compressed full-curve digest.

Output family decisions never receive an intended target. Sources use the unchanged core measurements at the exact original frames; outputs reuse hash-bound existing core observations. The unchanged family helper interprets every alternative. One neutral offset is added once (native2048/reference2419); no per-case delay/gain/polarity/frequency fit. Natural nonstationarity and the helper’s stationary assumptions limit support; no universal invariance, listening or sonic-identity conclusion follows.

Report SHA256: `b42752b49b0ec2ffcd3a4b8f5d801d5cae309c75c365fa3153cc7c07d331b659`. Plan SHA256: `f2e18f5d33e155daf80f2d4e7a5b8d7ba9e8664f4178bb2f61344bb9b832579e`. Method SHA256: `ed8cca369a7e0bd4dad8b93b6a9d8869d73383f5a4816500fa4d3062ce4048f4`. Family helper SHA256: `fc12136ff1ce0c5e7dbeb3e623b669e3c7060b9dab3c2594678217c1b6ba5f1d`. Full local compressed curve SHA256: `f0a88d07d62bca287f07f789b750ffa41777f309573a1a138c0bcb88f2774a68`.

Reproduce with fresh output paths:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent053_analyze.py --output /private/tmp/agent053-repro.json --detail /private/tmp/agent053-repro.jsonl.gz --markdown /private/tmp/agent053-repro.md
```

`agent053_compact.py` verifies all 1,920 detailed frame records and emits the public scalar whitelist from that full scalar result. It performs no family estimation or rendering.
