# P100 source selection at Agent085 cutoff

Keep the current C011 Robot and tracker corrections and the mode/preset button
fixes. Preserve the existing control mappings and transparent neutral behavior.
Continue the TD-PSOLA investigation with C010-r5's constant pulse amplitude
`A=1`, but do not replace the production engine yet. Keep C033 and C035-r2 as
research candidates. Present evidence supports useful improvements, not a
whole-plugin sound-equivalence claim.

This is a selection review of existing scalar reports, not a new capture or
independent recomputation of their audio. Six capture-report hashes, the adopted
protocol and the pitch-family helper match their declared digests. The adjacent
JSON binds the exact read sources and records the comparison limits. No audio,
held-out files, vendor implementation, builds, runtime changes or installations
were accessed or performed.

## Changes ready for integration review

The Robot target correction from MIDI72 to MIDI60 fixes an observed octave
mismatch. Pitch remains an offset from that target. C043 resolves 36/42
diagnostic mode windows, with missing/ambiguous families retained, and preserves
all 28 captured non-Robot sentinels. The later C011 Robot grid resolves 10/15
native stationary cases; every resolved case meets the original 20-cent budget.
Five unresolved cases, gaps and acquisition remain distinct from the corrected law.

The tracker maximum lag `ceil(sr/(decimation*65))+1` repairs the excluded 65Hz
threshold crossing. The original lower-bound fixture had energy but no voiced
tracker samples. The component comparison supports the exact cause; the
25-check actual native functional suite passes with the correction. This does
not by itself prove continuous 65–1000Hz grain eligibility at every rate.

The mode and preset press targets and single-press menu should remain. Existing
evidence has eight actual Chrome checks and nine native/asset checks passing;
one unavailable historical-binary comparison is skipped. Seven factory/manual
preset pairs produce equal audio with final control/reset conditions matched.
Actual installed MPC touch/click and reload checks remain separate.

## Preserve these laws

| Control | Selection and evidence | Remaining limit |
| --- | --- | --- |
| Pitch/Transpose | Preserve frequency ratio. Baseline resolves 32/36 stationary native rows, all resolved errors below 0.100cent. | Four unresolved rows remain; wet level/timing is a separate problem. |
| Formant | Preserve `2^(s/12)`: 0.5 at −12, 2 at +12. All 18 synthetic isolated rows preserve input pitch. | Natural +12 level excess is 6.06–7.09dB; upper bands and spectral shape still differ. |
| Quantize | Preserve nearest input MIDI note followed by Pitch. Fractional-order and stationary captures support it. | QGLIDE family coverage is 68/96 native and 10/96 reference, preventing a complete lag or hysteresis ranking. |
| Robot | Keep MIDI60 plus Pitch. | Unresolved high/low cases and model-envelope mismatch remain visible. The compatibility preset name `Robot C5` is unchanged. |
| Link | Preserve effective Formant = Formant + linked nominal Pitch. All 28 audited logical states read back correctly. | Static directions do not qualify toggle dynamics or every combined extreme. |
| Drive | Preserve production until a candidate passes broader acceptance. | Improved relative gain or one harmonic phase does not establish overall improvement. |
| Mix | Preserve linear blending. Native endpoint coefficients differ from `(1-m,m)` by at most 2.57e−8; LAB is close to linear. | Equal-power would obscure wet-engine levels. Wet/dry impulse peak gaps are 344 native versus 220 LAB frames, a descriptive timing difference. |
| Bypass | Preserve aligned dry and precedence over Output/Mix. All eight on rows meet the adopted ±0.1dB body budget. | Toggle/recovery and independent stereo coverage remain pending. |
| Output | Preserve post-mix `10^(dB/20)`. All 282 measurable channel/scope observations pass; maximum gain error 0.000002424dB. | No LAB counterpart; automation and intermediate natural trims remain untested. |

Do not add a universal −2.7dB pad or reference-like startup noise. The seven
baseline native neutral recordings reconstruct their input at fixed 2048-frame
delay with maximum error at most 2.385e−7, and native silence is zero. The LAB
neutral discrepancy is source- and frequency-dependent. A fixed pad cannot
explain it and would change the working transparent contract.

## Grain gain selection

The three fixed pulse gains express different models: `F/P` preserves coherent
pulse area, `sqrt(F/P)` preserves an incoherent energy approximation, and `1`
preserves source pulse amplitude. Coherent overlap, startup and changing grains
prevent treating any one as a universal RMS rule. All are unity at P=F=1.

Agent027's actual five exactly matched H250 isolated states show these steady
candidate-minus-LAB RMS differences, without waveform gain fitting:

| Setting | Energy `sqrt(F/P)` | Constant `1` |
| --- | ---: | ---: |
| Pitch−12, Formant0 | +5.042dB | +2.032dB |
| Pitch0, Formant+12 | +5.045dB | +2.034dB |
| Neutral | +2.371dB | +2.371dB |
| Pitch+12, Formant0 | −0.682dB | +2.328dB |
| Pitch0, Formant−12 | −0.678dB | +2.332dB |

Constant amplitude substantially reduces the control-dependent swing, but
worsens the last two reference-level errors. This is why `A=1` is the preferred
continuation rather than a declared winner. Shared H65 peak 1.245725 and a
Formant+12 startup peak above unity remain unmodified float headroom findings.

C006 is unsuitable for promotion: actual Pitch−12 retained the source family
and Formant+12 doubled it. C007 has no actual native audio qualification.
Original C010 demonstrated real H250 grains but failed 65Hz eligibility with
complete fallback. C010-r2 repaired the explicit estimate margin and geometry;
its area gain remains a frozen comparison rather than a default choice.

C010-r5 adds tracker-derived modes and eligible Link while retaining separate
clocks. Agent061's final hash-checked report verifies 14 query/off pairs, 28
outputs, zero retries, matching PCM, engineering/readbacks and fixed 2048-frame
neutral delay. Its target-free stationary screen supports 22/23 windows within
20cent, with zero supported failures and one missing-fundamental case unresolved.
Neutral equals frozen r4. Two Quantize boundary plateaus differ from LAB by
about 97cent; history/boundary parity remains unresolved. RH65 Robot peaks above
unity remain visible. Link ±12 fits −12.00/+11.95st; combined F outside [0.5,2]
explicitly falls back. No exact-control reference exists for those Link cases.
Geometry over 8–192kHz does not qualify actual all-rate sound, rapid forced
generation toggles, natural/unvoiced input, automation, stereo, alias, CPU or
listening. Continue r5; do not promote it.

## Drive selection

C033's bias sign corrects five qualified H2 phase differences by 141.3–175.6°,
while preserving the sine magnitude/compression gaps. On H125 its shape error
worsens at Drive50/75/100 from 7.26/4.02/2.71 to 8.78/5.52/4.49dB. Keep the
phase-orientation experiment; do not promote it globally from the sine result.

Actual C035-r2 reduces relative D220 H1 Drive-increment error from 2.561 to
0.588dB, improves high-level compression and improves all eight natural-anchor
shape comparisons. However, 14/18 nonzero D220 absolute H1 errors worsen.
Drive100 high-input H2 is −44.56dBc versus LAB −22.17dBc; offset recovery at
100ms is −93.11dBFS versus LAB −54.70dBFS. Relative taper and shape improvements
therefore coexist with absolute-level and transient regressions. Extra per-sample
transcendental operations also need resource checks. Keep it unpromoted.

## Completion boundary

Select and freeze an integrated candidate before fresh full-matrix qualification. Keep absolute metrics, unresolved
families, quiet D002 and natural exceptions beside shape diagnostics. Measure
changed rates/blocks, reset/automation, asymmetric stereo, unvoiced/transient
behavior, latency and resources. Hold out new material until source, build,
runtime and rules are independently frozen. Listening preparation alone is not
listening acceptance.

Meter evidence retains its original failed notification-count screen: 158
callbacks were observed against 157 expected because of the first-block reset
notification. Its exact-amplitude diagnostic also fails by floating rounding. Four original
auxiliary state outputs remain pending. This selection does not complete the
100-agent campaign or authorize a merge, push, installation or capture.
