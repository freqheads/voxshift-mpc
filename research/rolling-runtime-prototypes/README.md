# Rolling runtime prototype archive

These patches retain the plugin-specific part of an unqualified CPU experiment.
They are not applied by ordinary builds and do not change the Studio default,
installed plugin, parameter/state schema or current shared 9f pin.

- `plugin-batch-prefill.patch` preloads both source/spectrum channels before the
  existing per-channel FFT/envelope order. Rejection retries the original
  per-channel history path; the first attempt never mutates input histories.
- `neon-study-activation.patch` preserves the exact single-translation-unit
  macro activation used by the SDK experiment. It is not a production build
  setting; future integrations require consistent macros across all units.
- `sdk-include-order.patch` is the exact measured temporary SDK delta. It places
  the project source include directory before installed DSP Lab headers, making
  explicitly declared overlays effective. All five measured variants used the
  same private SDK change. No maintained SDK file was changed.
- `private-cpu-driver.patch` is the exact frozen-driver delta against the
  maintained driver. It binds the study manifest and requires **all five**
  untimed preflights to match the declared9f reference before any timing.
- [Provenance](provenance.json) binds sources, libraries, flags/fixtures and
  patch hashes. Generic implementations and scalar/proof records live in the
  [DSP Lab archive](https://github.com/freqheads/dsp-lab/tree/codex/adaptive-period-hints/research/arm64-runtime-prototypes).

## Recorded outcome

At 48 kHz / 128 frames, scalar, NEON, paired-history and combined means were
4.473493, 3.908412, 4.334081 and 3.762015 ms respectively. Each was compared in two
AB/BA pairs with Studio; cross-candidate values are **not** paired speedups.
All exceeded the 2.667 ms deadline. Public summaries retain every pair and maxima;
private raw callback arrays retain all outliers. This standalone callback study
is not physical monitoring latency or MPC application scheduling qualification.
Zero fixed output buffering does not establish corrected pitch or a transformed
feature within a universal 5 ms. Quality and production promotion remain blocked.

## Reproduction boundaries

Use disposable source copies matching the exact baseline hashes, not an assumed
current main. Generic patches apply to shared 9f; the plugin prefill delta applies
to the recorded `LowLatencyVoiceEngine.h`. The private SDK patch intentionally
changes include precedence only inside the study. Prototype libraries must be
labeled 9f **plus source overlays**, not unmodified published-package binaries.
Enable `DSP_LAB_ROLLING_YIN_NEON=1` consistently only for the NEON/combined cases.
Keep source topology, settings, fixtures, float arithmetic and gain/latency policy
as recorded. Do not normalize, align or fit outputs to obtain a pass.

The archived driver delta retains its historical temporary `ROOT` and revision
marker. For a new run, explicitly choose an owned adapterroot, reconstruct the
study manifest from the shared scalar archive, and bind new source/binary/plan
hashes. Source hashes are authoritative; the historical root revision marker
alone is not a source-tree identity. Do not reuse old authorizations or execute
these archived patches as a deployment recipe. Hardware execution needs the
existing fresh plan-bound coordination gate. Keep recordings on the Mac; only
synthetic generated workloads belong in this device protocol.

No generic framework, header implementation copy, executable or audio is stored
here. Earlier 9f native/VST3 and local-vocal acceptance stays separate. Raw private
artifacts remain at `/private/tmp/voxshift-rolling100-prototype-cpu001`.
