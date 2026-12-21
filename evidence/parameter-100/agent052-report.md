# Agent052 Robot Pitch-knob law

Actual retained Robot output supports the expected MIDI 60 + Pitch law on the resolved subsets. Direct native octave-step errors are at most 0.0563 cent; this does not establish complete source invariance or fill missing fundamentals.

## 1. Method and controls

Reuse Agent051's 15 steady pairs at 65/110/220/440/880 Hz and Pitch −12/0/+12. All 60 processor/view observations exactly match the hash-bound full all-alternatives adjudication. No estimator or WAV was rerun. For each same-source pair, ratio=f(upper)/f(lower), expected ratio=2 per 12 semitones (4 over 24); cents=1200log2(ratio/expected). No fit or intercept adjustment is used.

All 15 normal-host steady manifests per processor were hash-checked: five exact physical readbacks each at −12, 0, +12 semitones; Robot readback also matches. Agent051 separately verified all 35 captures per processor. Both raw and fixed-neutral views remain; fixed offsets are native 2048/reference 2419 frames, applied once, with no per-case alignment.

## 2. Direct measured ratios

Each cell gives observed ratio (error from ideal in cents), using the fixed-neutral view. “Unresolved” retains the endpoint family failure and is not counted as a working step.

| Processor/source Hz | −12→0 (ideal 2) | 0→+12 (ideal 2) | −12→+12 (ideal 4) |
|---|---:|---:|---:|
| native/65 | Unresolved | Unresolved | Unresolved |
| native/110 | 2.000020586 (+0.0178) | Unresolved | Unresolved |
| native/220 | 2.000021232 (+0.0184) | Unresolved | Unresolved |
| native/440 | 1.999970975 (-0.0251) | 2.000051262 (+0.0444) | 4.000044472 (+0.0192) |
| native/880 | 1.999985323 (-0.0127) | 2.000064972 (+0.0562) | 4.000100588 (+0.0435) |
| reference/65 | 2.000036359 (+0.0315) | Unresolved | Unresolved |
| reference/110 | 2.000056497 (+0.0489) | 1.990774193 (-8.0045) | 3.981660858 (-7.9556) |
| reference/220 | 1.999972405 (-0.0239) | 2.004691879 (+4.0566) | 4.009328438 (+4.0327) |
| reference/440 | 2.001047444 (+0.9064) | 2.000213930 (+0.1852) | 4.002522972 (+1.0916) |
| reference/880 | 1.999985957 (-0.0122) | 2.000117391 (+0.1016) | 4.000206695 (+0.0895) |

Every resolved pair increases with Pitch. Native resolves 4/5 lower steps, 2/5 upper steps and 2/5 endpoint spans; reference resolves 5/5, 4/5, 4/5. Full three-setting curves are supported only for native 440/880 Hz and reference 110/220/440/880 Hz. Native direct errors peak 0.0252/0.0563/0.0436 cent respectively; reference 0.9065/8.0045/7.9556 cent. Raw-view maxima are 0.0249/0.0561/0.0442 cent native and 0.9161/7.9979/7.9533 cent reference. Exact raw/fixed ratios and endpoint frequencies are in the JSON.

## 3. Working behavior and remaining coverage

Expected targets are 130.812782650/261.625565301/523.251130601 Hz (MIDI 48/60/72). Native resolves 10/15 states; reference 14/15. Every resolved state satisfies the unchanged 20 cent target screen; an unresolved state cannot pass. Fixed-view maximum absolute target errors are 1.8258 cent native and 5.7816 cent reference. The 10 jointly resolved native/reference states differ by at most 2.3184 cent (raw 2.3132 cent).

Native 65 Hz is multiple-family unresolved at −12 and 0, then insufficient/off-grid at +12. Native 110/220 Hz at +12 have missing-fundamental evidence; their retained ~37.37 Hz primitive alternatives are not output-note assignments. Reference 65 Hz/+12 has no voiced periodicity. Both views retain exactly this roster and all supported alternatives; every original YIN/grid alternative remains in the bound full local JSON.

## 4. Source law and limits

The captured build declares physical Pitch −12..+12. In voiced Robot frames, shift=smoothedPitch+60−trackedMIDI, then clamps shift to −36..+36 before converting to a frequency ratio. With settled Pitch, an exact tracker and no clamp, algebra gives MIDI 60 + Pitch and double frequency per 12 semitones. The conditional source target is monotone, with possible clamp plateaus. Unvoiced processing uses Pitch alone. Tracker gates, 65..1000 Hz search limits and ambiguous/subharmonic tracking prevent a universal actual-output claim; no tracker telemetry was captured.

At 65 Hz/+12, the nominal required shift is 36.1079028 semitones, beyond +36. Under exact tracking the clamp would give 520 Hz (-10.7902806 cent from target). This is a theoretical limit, not an observed family assignment. The original 20 cent screen is unchanged. No fractional Pitch sweep, continuous monotonicity, complete source invariance, listening/identity or hardware verdict follows.

## 5. Bindings and reproduction

Capture report SHA256: `b42752b49b0ec2ffcd3a4b8f5d801d5cae309c75c365fa3153cc7c07d331b659`; root independently checked 391 original artifacts and 70 outputs. Agent051 public observations SHA256: `7e72451cb1b47ac956bf97ab2db7644d3e9e36e55975fef5db96dcaf8850fde9`; full all-alternatives family JSON SHA256: `6e16694c318e2c8ada6394cc3224997b97fdb39688261744bda285c63954713d`. Binary and captured source digests are in the numbered JSON; no production/runtime/framework changes occurred.

Reproduce with the pinned interpreter, from the task checkout:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent052_analyze.py --output /private/tmp/agent052-repro.json --markdown /private/tmp/agent052-repro.md
```

Use fresh output names; the script refuses overwrites. It reads bound JSON/manifests and captured build source only; it never opens audio, loads a plugin, changes a family, or renders.
