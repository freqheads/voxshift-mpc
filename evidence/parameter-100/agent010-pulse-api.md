# C010 localized pulse candidate

C010 is an isolated own-source DSP experiment. It compiled once through the
unchanged SDK Builder with the pinned DSP Lab interpreter. No plugin has been
loaded and no audio has been rendered by this implementation task.

The immutable birth law is

    S_k = T_k/F_k
    G_k = F_k/P_k
    q_k = a_k + F_k*(t-s_k)
    y(t) = sum_k G_k * Hann((t-s_k)/S_k) * x(q_k)
    t = n-D

Hann is zero outside `abs(t-s_k)<S_k`. Support never grows to fill a synthesis
gap. There is no instantaneous weight division. For stationary period T,
synthesis spacing T/P, and a constant source, average pulse area is preserved:
`(F/P)*(T/F)/(T/P)=1`. This preserves DC area, not arbitrary signal RMS or peaks.
The fixed gain reaches four at the nominal P=.5/F=2 endpoint; raw headroom,
aliasing, stereo behavior and perceptual quality remain unqualified.

The source clock, synthesis/analysis phases, confirmed source anchors,
Catmull-Rom stencil guards and fixed delay follow frozen C006-r2. Actual accepted
tracker frequency must be finite and in [65,1000] Hz; it is never clamped into
qualification. Only Transpose/Link-off with P/F in [.5,2] and supported rate
8--192 kHz is eligible. Accepted source intervals select the pulse path even
when its instantaneous weight is zero. Missing accepted epochs or unsupported
source intervals select the aligned original own-source STFT. Selection uses
the delayed source-generation tag. No STFT blend fills a pulse gap. Direct
eligibility edges and immutable grain snapshots can create discontinuities.

The dry delay and Drive/DC blocker/Mix/Output/Bypass arithmetic are unchanged.
The complete entry, manifest and LegacyEngine are byte-identical to frozen
C006-r2. Production source is not copied again during native rendering.
No generated/noise startup is present. The 1024-grain capacity proof covers
persistent generations; adversarial repeated input reacquisition faster than
the synthesis clock remains outside that capacity qualification. Failures are
counted. A failed read outputs safe pulse zero, not a hidden STFT replacement.

All expired grains are compacted by their actual right support at source time.
This handles nonmonotonic supports while retaining older input generations
still required by the delayed clock. Generation tags exclude their contribution
from new source intervals. Epoch history resets on reacquisition; source audio
history and still-needed older grains do not.

`comparison/parameter100_pulse.py` exports:

* `generate_project(output, parent_report=PARENT_REPORT)`: creates a new absolute
  standalone SDK project from attested C006-r2; existing output is an error.
* `build_project(project, report_path=None)`: invokes the unchanged C006 SDK
  wrapper, verifies frozen derivation records and emits full source/compiler/
  framework/binary provenance; it performs no host test or installation.

The template is `comparison/native_templates/Parameter100PulseEngine.h`. The
generated project names its copied header `src/Parameter100Engine.h` so frozen
entry source stays byte-identical. The sibling `agent010_exportoff.py` changes
only the private-export definition and uses identical audio/counter source.

Private `voxshift_p100_observer(AEffect*,void*,size_t)` ABI v3 has 800 bytes and
alignment 8 on this arm64 build. Its exact C007 v2 field prefix is preserved;
v3 appends pulse-zero, safety-zero, read-request, expired/obsolete-grain,
unsupported-frequency, missing-epoch, gain and raw pulse-peak diagnostics.
The independent sizeof/alignof/offsetof probe binds all 62 fields plus the
192-byte SDK AEffect/object offset 96. Query only a stopped, suspended, live
instance through `parameter100_pulse_observer.make_observer_callback` and the
existing `candidate_host.render` callback lifecycle. Detached finite JSON is
returned; no native pointer escapes.

`minimumRead` initializes to int64 maximum, `maximumRead` to int64 minimum.
Each requested stencil updates both; a snapshot with no reads returns zero for
both and `readRequests=[0,0]` distinguishes that state. `qualifiedSamples`
includes intended zero-support pulse samples; `pulseZeroSamples` counts them.
`qualifiedSamples+fallbackSamples+safetyZeroSamples=samples` per channel.
Every stencil/capacity/anchor/support/missing-epoch/safety-zero failure blocks
engineering qualification. No positive `minimumQualifiedWeight` floor exists.
The v2 pending/neighbor/late-finalization fields and original division/low-weight/
acquisition fields remain zero because C010 does not use those mechanisms.

Mathematical calibration binds the law before native output: 25 P/F cases,
9375 stencil geometries, DC pulse-area quadrature, neutral Fourier coefficients
and independent grain-transform quadrature. For a unit cosine, Pitch -12/F0
predicts amplitudes [.5,1,.5] at [.5,1,1.5] times input f0. Pitch0/Formant+12
predicts [.5,1,.5] on [1,2,3] times input f0. This demonstrates restored pulse
families mathematically, not observed native pitch/formant accuracy.

The exact proposed native plan is `agent010-prospective-plan.json`: three
export-off/query smoke pairs (Pitch-half, Formant-up, unity at H250), then root
continuation before the remaining 42 declared pairs. Existing public synthetic
inputs, fresh instances, complete readbacks, raw outputs and failures are retained.
There is no reference, natural/held-out, vendor, license or cryptographic access.
