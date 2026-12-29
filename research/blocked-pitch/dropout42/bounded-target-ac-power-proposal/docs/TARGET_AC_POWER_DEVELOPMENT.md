# Developer notes for the optional source proposal

The source overlay is a cleanup of one guarded prototype, not a new sound
design. It removes the known discontinuous compatibility policy, renames only
the target-power API and diagnostic names, and retains the bounded policy's
calculation. Existing/off and bounded are the only accepted setup values.
`capLimited` remains distinct from matched supported energy.

No maintained file, runtime/tool dependency pin, native control/state ID,
preset, UI asset or renderer default changes here. The complete Studio source
branch remains unchanged. The existing default-off heap-setup guards, sinc
preparation and cached-source preparation sections are byte-identical to both
the maintained input and guarded prototype; their hashes are recorded in
`source-proposal.json`.

Use DSP Lab for all reusable build/capture transport, workspaces, provenance,
signal/metric helpers, timing and listening-page infrastructure. Keep target
support selection, stereo pooling, coefficient normalization, acceptance policy
and renderer composition in VoxShift. The proposal adds none of those generic
mechanisms locally.

The historical runtime and tools are separate immutable inputs. The relevant
research runtime is `58b0d3df78611089b80d910fad3a3295360c69d2`; its tools are
`3160e600016fb92effabd4c3dd222598dac817c8`. The ordinary maintained Studio pin
is not silently substituted for that runtime, and no historical environment is
upgraded in place. A future integration requires an explicit published pin
decision and complete consumer validation.

Review the patch against the maintained header, then compare its DSP expressions
against the guarded prototype. In particular preserve:

- Source/target coefficient summation order, `std::norm`, division, square root
  and scalar-multiplication placement under each original contraction policy.
- Invalid/nonfinite/subnormal handling and exact ratio-equality bypass.
- DC bytes, common stereo scale, source tables, gain/voicing/innovation laws,
  target C1 scaling, capture/retune clocks and phase settings.
- Validation before committing either audible channel and the existing
  narrow-to-Float/denormal behavior.
- Model entry/release and default-off heap preparation unchanged.

The current target-level audition still pulses in both cases. Do not enable
this policy automatically, advertise it as the pulse repair or transfer prior
listening results to the clean source. The remaining source/periodic/innovation
interaction needs its own controlled investigation.

See [validation](TARGET_AC_POWER_VALIDATION.md) for the exact preservation
sequence before any integration consideration. A proposed source is reviewable
without compiling or installing it; none of those operations is authorized by
this document.
