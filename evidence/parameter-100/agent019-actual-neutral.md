# Actual neutral response

Preserve VoxShift's transparent neutral contract. At Pitch 0/Formant 0/Transpose/Drive 0/Mix 100, Link 0/Bypass 0/Output 0, all seven unchanged baseline recordings reconstruct their source after the fixed 2048-frame delay: complete-recording maximum errors are at most 2.385e-7. Native ZERO is exactly zero. No production change is proposed.

This read-only audit uses the completed 338-output baseline and 14-output SS220 supplement, 48 kHz/block 128, fresh instances, fixed native 2048/reference 2419 impulse delays. Raw recordings, startup and tails remain intact; 58 file-record reads were rehashed after analysis. Full scalar/pitch/harmonic curves remain local. The reproducer and compact anonymous evidence are adjacent agent019 files.

The same fixed −2.708 dB source-gain diagnostic is used everywhere, with no per-case fitting or PCM changes. It reduces some level error but does not explain neutral LAB:

| Input | LAB/source window RMS gain, left dB | Fixed-pad waveform error relative to LAB, dB |
|---|---:|---:|
| H125 | −2.7867 | −19.70 |
| H250 | −2.3715 | −19.58 |
| D220, −30/−18/−6 dBFS peak | −2.7077/−2.7052/−2.7333 | −16.85/−16.80/−16.42 |
| D001 | −2.4373 | −14.59 |
| D002 | −2.7765 | −18.45 |
| D003 | −2.5116 | −15.57 |
| D004 | −2.7462 | −19.82 |

Known-source harmonic gains across 125–8000 Hz on H125 span −27.676..+3.292 dB; H250 spans −6.414..+2.928 dB. Even 250 Hz differs between the two excitations (+0.266 versus +2.928 dB). Fixed-delay phase also varies by harmonic. These are source-specific harmonic observations, not an identified linear transfer function. D220 H1 gains are −2.7077/−2.7062/−2.7421 dB, with H2–H8 distortion proxies −48.20/−36.36/−26.94 dB. SS220 H1 stays near −2.708 dB at its four lower levels; that does not establish a universal pad.

Reference preroll is byte-identical to reference ZERO for every input. ZERO starts at frame 33, peaks 0.00615046 and settles to −1.77836e-6 DC (about −115 dBFS). Its full RMS is −59.38 dBFS. This deterministic startup/DC remains in all measurements; no subtraction or source-independent startup/noise synthesis is proposed. Post-delay reference tail peaks range 0.000862–0.174291 across these inputs.

D002 retains all 96 pitch windows: 79 source-below-floor windows are actually silent. Native RMS there is 0..3.10e-13; reference RMS is 1.78e-6..8.66e-4. Only 3 windows select periods on each processor, all with alternatives. Native preserves all input voicing decisions. Reference changes 42/96 decisions on D001. First-YIN minima remain observations, including D001's ambiguous high selections; no F0-family or quality verdict follows.

These are single-condition measured differences, with no fidelity threshold or listening verdict. They reject the simple-pad explanation for this corpus while preserving the existing native neutral behavior.
