# Agent046: Quantize transition and history bounds

The retained QBOUND data show **the same output note class for every paired
source pitch** in both raw and fixed-neutral-delay views, for native and the
licensed reference. All 12 source families and all 48 output families resolve;
no missing case or alternative was removed. Four interior pairs approach the
same pitch from opposite directions. The MIDI57.4 pair includes initial startup;
the MIDI57.6 pair includes the repeated turning plateau, so those two pairs have
more limited history interpretations.

These are interval bounds on the aggregate late response under the existing
500ms plateau schedule. Conditional on a monotone effective threshold for each
direction, the observed note-class changes give:

| Quantity, nominal source coordinates | Native | Licensed reference |
| --- | ---: | ---: |
| Ascending effective transition bracket, MIDI | 57.49–57.51 | 57.45–57.49 |
| Descending effective transition bracket, MIDI | 57.49–57.51 | 57.45–57.49 |
| Threshold bracket relative to nominal57.5 | −1 to +1cent | −5 to −1cent |
| Signed ascending-minus-descending threshold interval | −2 to +2cents | −4 to +4cents |
| Width if conventional nonnegative hysteresis is assumed | 0–2cents | 0–4cents |

The endpoint convention is unobserved, so the reported intervals are closed
conservative envelopes. Zero hysteresis is compatible; identical sampled note
classes do not prove its exact absence. The report also retains separate bounds
in independently measured input-estimator coordinates. Those coordinates do not
measure either processor's internal tracker and have no calibrated detector
confidence interval.

Both reference MIDI57.49 plateaus resolve near MIDI57.971, in the MIDI58 class;
the corresponding native plateaus resolve near MIDI56.997, in the MIDI57 class.
Because the reference behavior repeats in both directions, its shifted effective
transition bracket does not establish a history split. A source-domain threshold
offset and history hysteresis are different possibilities. Tracker bias,
quantizer bias and reference implementation details cannot be identified here.
The MIDI57.49 and57.51 inputs are only one cent from the nominal boundary;
independent input-family support does not reveal the internal detector decision.
No quantization-law defect or new failure is claimed from the near-boundary
nominal disagreement. Native's original all12 nearest-note observations remain
within0.4022cent; no target adjudication or screen was changed.

The maximum absolute descending-minus-ascending pitch residual is0.01285cent
native/0.05218cent reference in the raw view, and0.02032/0.06323cent after the
single neutral delay. These are observed residuals, not error bars or new gates.
All six pairs retain source/output families, RMS, exact windows and note-class
options in the JSON.

The hash-checked captured native source uses hard `std::round(tracked_MIDI)`
with no separate selected-note latch or directional threshold in the Quantize
expression. Recursive input filters, tracker ring/update cadence, STFT frames,
previous-frame phase/frequency and overlap-add retain history. Absence of an
explicit note hysteresis branch therefore does not exclude effective tracker or
frame history.

The fixed view summarizes300–500ms after each plateau starts. Raw views and their
uncorrected timings are also retained. A200ms family aggregate provides no
transition timestamp or every-sample stability proof. This finite500ms schedule
cannot settle asymptotic behavior, sub-grid history, dynamic contours, listening
quality or sonic equivalence.

`agent046_analyze.py` checks the exact complete26-output report, all132 referenced
capture/input file records and18 source/build/runtime dependency records. It
cross-checks all24 scalar rows and60 source/output family results against the
retained full diagnostics, then performs only paired subtraction and interval
arithmetic. The root's independently verified147-artifact archive attestation is
bound separately. Integrity hashing reads retained file bytes; no PCM was
decoded, no estimator was added, and no plugin was loaded or rendered. No
source/runtime/host/install/held-out state changed. The JSON's zero audio-read
count refers to decoded PCM reads.

Reproduce into a new path, preserving existing evidence:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent046_analyze.py --output /private/tmp/agent046-reproduced.json
```

Method: `agent046-quantize-history-method.json`.
Results: `agent046-quantize-history.json`.
Full original observations, raw levels/timing, PCM, failed first capture attempt,
all YIN candidates and all primitive-family grids remain retained and are bound
by the report's aggregate digests.
