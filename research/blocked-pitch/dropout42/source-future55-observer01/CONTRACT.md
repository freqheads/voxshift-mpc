# Causal future source-prediction observation

The failed retrospective54 check is preserved. Every fixed requested frame
was a capture birth with newest raw support age3; none met its unchanged >16
held-out-support guard. This is a distinct prospective observation on those
same three anchors, not a relaxed guard or a moved favorable window.

At each original anchor 17796, 17922 and 464889, the observer computes all
source-only model predictions for future samples1..32, for both channels and
all33 shifts (0, -1, +1, ..., -16, +16 input samples). They are frozen immediately,
before any future raw input has been written. The anchor current generation
must be born on that exact sample, both models/read paths must be available,
and both generations' complete raw table-support latest indices must precede
the first future input. Zero-shift/zero-future prediction must bit-match the
actual anchor inModel. No table, reader, history or DSP state is mutated.

The source arrays and blend weight are frozen at the anchor. Each generation's
captured sourceHz maps a common input-sample shift/future offset into its
coordinate, seeded by the actual global source carrier at the anchor. This
is an explicitly frozen prediction, not a reconstruction of historical or
future actual global-carrier DSP output. The exact existing selected Sinc
float32Fma/neon4 reader is borrowed by const reference. Predictions remain
unchanged if live generations are replaced before the observation.

At anchor+16, the observer saves actual future1..16. Only these sixteen samples
may train per-shift/per-channel gain in0..4. At anchor+32 it saves future1..32;
future17..32 is a strict holdout. Neither training nor holdout input participated
in source-array construction. Prediction arrays and first16 raw samples must
bit-match across both observations. All33 train/holdout scores and zero/unit-gain
comparisons survive, with exact training ties resolved in fixed shift order.
No held-out selection, target fit, normalization or sound-quality pass exists.

Each of six native Float64 records has48 header fields, stereo raw future32
(only the first horizon values defined), and stereo33x32 frozen predictions:
2224 doubles total. Invalid status records remain failures; they do not produce
favorable fitted scores. DSP Lab temporary workspaces own the raw sidecar and
dense trace; only hashes, metadata and scalar errors may survive cleanup.

The ordinary243 expressions, SDK-bcf engine/controls/settings, complete output
and whole trace must stay exact against retained released53 SDK observations.
This is default-off observer-only source. No audio was read, generated or
rendered during preparation; no compiler, browser, device or production change
is authorized here. The future runner still requires root review before use.
