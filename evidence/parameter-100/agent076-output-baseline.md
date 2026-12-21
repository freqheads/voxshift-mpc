# P100 agent076: actual Output gain and floating headroom

Preserve the current Output law and routing. All 24 adopted native Output rows have a same-profile, zero-Output match with every other control unchanged. All 282 measurable channel/scope observations pass the original 0.05 dB RMS gain budget. The maximum error is 0.000002424 dB; over whole WAVs it is 0.000002187 dB. These are functional measurements; Little AlterBoy has no Output counterpart and no reference-fidelity verdict is made.

The hash-checked complete 338-output baseline supplies H125/H250 at −24/−12/−6/0/+6/+12 dB and anonymous D001–D004 at −24/0/+12 dB. The fixed audible context is Pitch +7, Formant −3, Drive 25%, Mix 60%, Transpose, Link/Bypass off. All 24 used captures, their five retained records, six inputs, native binary, build sources, runtime and frozen execution sources were checked. Input PCM identities matched the plan; private identities remain in the local full report. There were no new renders, plugin loads, production changes or reference audio reads.

Each complete stereo float32 WAV is compared directly with its native zero-Output WAV multiplied by the declared `10 ** (nominal_dB / 20)` law in float64. No delay, gain or polarity is estimated. The analysis includes both channels, stereo RMS and gain balance, mid/side residuals, raw and existing fixed-neutral feature windows, and an exhaustive startup/body/tail partition. The fixed neutral delay remains 2048 samples. Startup includes preroll, delay and the first 100 ms of source body; body and tail retain every subsequent frame.

The largest known-law residual is 2.19118e-7 peak and 3.10035e-8 RMS. Nonzero-trim channel residuals are −145.36 to −131.06 dB relative to expected RMS across the reported scopes. Maximum left/right gain imbalance is 1.37659e-7 dB. The 48 raw-preroll channel observations and six D002 startup observations have zero baseline RMS; all 54 remain explicitly inconclusive, with exactly zero residual. D002 is retained at its original level. There are no nonzero-baseline cases with zero output. A complete local 50 ms curve retains 3,120 channel observations, including 438 zero-RMS cases; no measurable curve segment fails the same 0.05 dB screen (maximum error 0.000002448 dB).

All +12 dB rows retain samples above unit amplitude in the floating recordings. Lower tested values have none. Rounded measured whole-WAV values are:

| Profile | +12 peak L / R | Samples above 1, L / R |
| --- | ---: | ---: |
| H125 | 1.69458 / 1.69458 | 1107 / 1107 |
| H250 | 1.22980 / 1.22980 | 410 / 410 |
| D001 | 1.44804 / 1.41547 | 354 / 260 |
| D002 | 1.41306 / 1.41086 | 601 / 768 |
| D003 | 1.31525 / 1.34590 | 254 / 183 |
| D004 | 1.76503 / 1.76503 | 4223 / 4223 |

The 13,900 channel samples above 1 describe floating headroom, without an invented clipping threshold or general clipping verdict. Of those samples, 174 occur in startup and 13,726 in the remaining source body; none occur in the tail. Raw levels, tail residuals and quiet/zero cases remain in the evidence.

Physical and normalized readbacks pass the original absolute tolerances of 1e-4 units and 1e-6. The largest errors across all controls are 2.38419e-6 units (Mix 60%) and 2.38419e-8 normalized. Output readbacks are −24, −11.9999996424, −6, +0.0000007153, +5.9999992847 and +12 dB. The displayed values record float32 mapping/rounding; they do not require invented exact decimal gains or peaks. Known-law checks retain the nominal declared gain, including this small rounding residual.

Routing evidence is separate: source applies Output after Drive and dry/wet blending, then applies the Bypass crossfade. The existing 25-check legacy native report includes full Bypass with Pitch +12 and Output −12, with zero delayed-dry error in its 16-bit WAV path. This audit hash-checks and cites that evidence; it adds no bypass or automation capture and does not present legacy integer audio as new floating evidence.

All six 0 dB rows compare a physical capture with itself and establish identity only. Natural −12/−6/+6 dB and automation/ramp behavior were outside the adopted matrix; no adopted Output row or matching zero capture is missing. No Output change is supported by this audit.

Reproduce with the pinned interpreter and `evidence/parameter-100/agent076_output_baseline.py`. The compact JSON keeps every match and channel/stereo scope result at nine significant digits. Its local full-report and private-inventory aggregate digests bind the complete precision results, retained identities and 50 ms curves. The already calibrated agent075 helper and its nine passing analytic tests are reused without changes or redundant reruns.
