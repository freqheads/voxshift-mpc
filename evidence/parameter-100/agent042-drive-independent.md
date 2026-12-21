# Agent042: independent Drive descriptor audit

Verdict: current results' Drive claims are bounded and supported;
no additional fidelity or listening verdict follows. Agent036 actual C035-r2
supersedes agent035's historical “never hosted” acquisition status: the final
catalog binds 44 native outputs. No capture, PCM, private manifest, heldout,
host, build, test, runtime or implementation change was performed here.

Scalar-only recomputation from agent036's 21 D220 rows gives baseline→C035-r2:
absolute H1 error RMS 2.667745→2.596945 dB; left-channel absolute RMS error
2.591436→2.576120 dB. These are different descriptors. Nonzero-Drive H1
increment error RMS is 2.560825→0.588482 dB, yet 14/18 absolute H1 errors
worsen. Increment scoring subtracts each processor's own Drive0 gain and
therefore removes the roughly 2.7 dB neutral discrepancy diagnostically;
it does not remove that discrepancy from audio.

Missing denominator label: agent035-report's absolute H1 aggregate
2.659→2.576 dB covers 18 nonzero cases (agent035_r2_analyze.py:128–129 uses
`[1:,4:]`); agent036's 2.668→2.597 covers all 21. These are compatible,
not a model/native regression. Label the historical denominator if cited.

Harmonic ratios are not absolute levels. At Drive100/-6 dBFS, reference,
baseline and C035-r2 H2 are respectively -37.822/-49.704/-57.280 dBFS,
or -22.171/-41.294/-44.559 dBc. The candidate worsens both deficits here.
All 63 stored pair/window H2..H8 union memberships recompute exactly from
the prominence flags; unilateral missing/excess harmonics remain included.
Phase qualification appropriately requires prominence in both processors.
Truncated harmonic sums establish neither total THD+N nor alias rejection.

Own source has both inner `amount` and outer `drive_` blends
(VoiceEngine.h:304,366): unity-blocker nonlinear weight is amount², not
amount. The blocker modifies that simplification at finite frequency;
settled DC gain is 1-amount. C035-r2 retapers both blends to sqrt(d), giving
weight d. Neither equation alone proves transient equivalence.

Agent034's low-amplitude raw recovery is startup/DC-confounded; fresh-instance
odd/even algebra is not physical-kernel identification. Agent036's fixed
10 ms cells contain 2.2 cycles at 220 Hz, with envelope/group-delay/noise
confounds. Its shorter/quieter observed tail cannot identify attack/release,
hysteresis, or a reference mechanism. All four natural anchors, including
quiet D002, remain necessary; their eight improved profiled-shape diagnostics
do not erase absolute-level regressions or establish pitch/listening fidelity.

Provenance: verified all six agent036 analysis-source SHA links, baseline,
C033/C035/SS220 catalog report links, and agent034 analysis/full-report links.
Agent036 JSON SHA256:
`541217b245899900165487bfb8be44fb1d4295428836095043f1da0c12179bcb`.
Scope: public reports, named source, and linked report bytes;
no blanket WAV/archive verification is claimed.
