# Agent 091 native stereo gates, before comparator rendering

This probe suite checks stereo routing in actual compiled VoxShift VST2 binaries
through unchanged `comparison/candidate_host.py`, DSP Lab `render_float32`, and
DSP Lab signal/metric primitives. It never loads a vendor plugin or any F400
reserved manifest/audio. It changes no comparison/framework/production sources.

The fixed settings are 48 kHz, block 128, Pitch 0, Formant 0/-3/+3/-12/+12,
Drive 0, Mix 100%, Link off, Transpose, Output 0 dB, Bypass off. All eight controls
are explicit, with adapter and physical-unit readback verification. Each capture
uses a fresh process and instance; double-open, program zero, one mains-on. The
uncompensated complete output includes 250 ms preroll, two seconds of excitation
and one second of tail. No output samples are discarded, normalized or fitted.

Ten fixtures compose DSP Lab primitives: silence; different-pitch stereo and
its swap; three duplicate-mono forms (left, right, negative-left); left-only;
right-only; and anti-phase left/-left plus its swap. Left/right pitches are 173
and 281 Hz, with declared harmonics and independent Gaussian noise seeds 40009101
and 40009102. Exact amplitudes and recipe are in the script and generated policy.
All fixture WAV/sample identities, captures, settings, readbacks and hashes stay
in new output directories. Failures are retained without replacement or retries.

Before any rendering, the absolute routing tolerance is maximum absolute error
<=1e-6 FS across the entire output for channel swap, duplicate mono, and absence
of induced silent-channel transfer. The latter compares the silent channel to
that channel's matched fresh silence output. Raw silence/startup output remains
reported in full, including first-100ms, leading, steady and tail windows; no
claim of zero raw silent output or raw-startup zero crosstalk follows.

The stricter independent-channel property compares stereo outputs to separate
duplicate-mono renders at the same <=1e-6 FS tolerance. It is reported separately
for whole captures and a fixed 0.9–2.1 s output window. Shared spectral tracking
may already violate this property in original/B088; such failures remain named
failures, without post-hoc tolerance changes or hidden exclusions. Differing
pitch, anti-phase and active isolated-channel comparisons all remain visible.

Anti-phase channel sums are descriptive, because inherited even-order input
color and shared startup can produce nonzero sums. The actual anti-phase routing
gate is equivariance under channel swap. No anti-phase polarity fit is applied.

Before/after source trees, source archives, build-identity documents, binaries,
runtime modules, adapter, executable, input and output hashes are recorded. These
tests do not assess reference fidelity, listening acceptance or MPC hardware.
