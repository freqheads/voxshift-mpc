# Explicit adaptive DEVELOPMENT amendment: activation and read advance

Declared after the source-control and initial R-grid results, before any S-family
source generation/output and before any new F400 reserved-content/audio access.
All 80 original R declarations and all outcomes remain unchanged and retained.
The R campaign finishes before changing its frozen adapter or adding S code.

The availability-only P001 control changes the mean spectral component from
P001's −0.002204 dB to +0.393043 dB against B088, while its residual component
remains improved. One natural +12-semitone case has an approximately +7.74 dB
spectral regression. Repeated-peak R variants share this conspicuous case.
Early persistent variants reduce that spectral penalty, without passing case
guards. This motivates isolating grain activation from clock/tracker behavior.
It does not show that the guarded behavior is perceptually worse or that an
unguarded signal-processing choice matches the reference.

After all 80 R results, select up to four parent declarations deterministically.
For each clock mode, take the eligible model with lowest primary mixed score
and the eligible model with smallest worst shifted component regression. Ties
use primary score then ID (for the primary slot, ID breaks exact score ties).
Deduplicate identical parents. If a clock has no eligible model, retain only its
lowest-primary model as an exploratory parent, explicitly labelled; do not force
that parent into final validation. All selection uses development data only.

For each parent, declare the Cartesian product of:

- Fixed read advance:0,8.75,17.5 full-rate samples, retaining the inherited
  `min(1,abs(smoothed formant))` engineering ramp.
- Activation:the original conservative availability gate, or zero extension.
  Zero extension permits blending toward the computed grain sum while voiced
  even when some grain history is not yet available. Every individual sample
  read retains its exact causal/stale four-point stencil rejection; unavailable
  reads contribute zero. No unchecked reads, buffer-bound weakening or output
  fitting is introduced. Period/read-excursion bounds include the chosen advance.

This produces at most24 declarations, of which at most20 are new perturbations.
Conservative activation with8.75 advance is a source-exact parent control; reuse
its already verified R evidence with explicit linkage, rather than fabricating
an improvement or rerendering it as independent evidence. Freeze exact S source,
generator, adapter, binary and protocol identities before evaluation. Preserve
the original R adapter snapshot and data if its API is extended for explicit
family loading; reuse the existing SDK/study/DSP Lab mechanisms and unchanged
154-case aggregation, not a copied host/metric harness.

Original/B088/P001 comparisons, 96-case natural primary weighting, raw/fixed
views and all individual regressions remain unchanged. The S family shares the
same development eligibility and final-selection rules, and joins the declared
phase-subset selection across completed development configurations. Parent
controls remain ineligible. Missing/nonfinite/error cases remain failures.
The strict fresh component means and +1 dB per-case guards against both
comparators are unchanged. No retuning/reselection after private access, no
sonic-identity claim from scalar gains, and no production/default installation.
