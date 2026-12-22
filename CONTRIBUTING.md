# Contributing to VoxShift

Contributions to sound, host compatibility, controls, documentation and tests
are welcome. Start with the [developer guide](docs/DEVELOPMENT.md) and
[build instructions](docs/BUILD.md). Plugin users can find controls and
installation in the [documentation index](docs/README.md).

## Choose a focused change

Open an issue describing a reproducible problem or proposed improvement. For
an audio problem, include plugin format/version, host or MPC OS, sample rate,
block size, settings and a short description of the expected result. Share
recordings only when you have permission; a small synthetic reproduction is
usually easier to inspect.

Create a branch for the change. Keep unrelated artwork, state, DSP and tooling
changes separate when they do not need to ship together. Preserve native and
VST3 identities, released control IDs, presets and saved-session compatibility.
Document deliberate compatibility changes explicitly.

## Share reusable infrastructure

Use the pinned [DSP Lab](docs/DSP_LAB.md) for all custom reusable infrastructure
and common parameterized DSP kernels. Extend it upstream when a capability is
missing; do not add a competing generic host, metric, browser, file or scheduling
framework here. Keep VoxShift's sound design, control mapping, UI, fixtures and
acceptance policy in this repository. Established SDK/JUCE/CMake tools remain
external dependencies.

A dependency upgrade needs an immutable published commit, synchronized pins,
a clean installation and affected consumer checks. Preserve archived reports
under their acquisition-time sources and tooling.

## Test and document

Use checks appropriate to the change:

- Documentation: verify links, code paths, format support and current commands.
- UI: regenerate source assets and run the skin/editor checks; state actual
  device or host interaction results separately from previews.
- DSP: run exact same-platform preservation tests, actual-format renders,
  automation/reset/tail cases and relevant ARM builds.
- State/adapter behavior: verify program changes, edited-state recall, parameter
  readback, lifecycle and actual host delivery through each affected format.
- Performance: retain raw balanced measurements and qualify callback deadlines,
  total CPU, hardware, settings and sound preservation separately.

The [developer guide](docs/DEVELOPMENT.md#validate-the-changed-layer) lists the
commands. Keep private audio and generated dense sample arrays out of Git;
retain durable scalar reports and source/input/binary identities. Do not
weaken thresholds or silently change fixtures to hide a regression.

## Send a pull request

Explain the concrete problem, resulting behavior and checks performed. Include
remaining host/device limitations. Update the user guide for a visible behavior
change and API/build documentation for a changed integration contract. Submit a
draft pull request while work or validation remains incomplete.

Building a plugin does not authorize installing it on someone else's device,
restarting an audio application or publishing a release. Keep those actions
explicit and preserve users' saved work.

VoxShift project source is [MIT licensed](LICENSE). Retain existing notices and
review the separate licenses for JUCE, bundled SDK components and artwork/fonts
before adding or distributing dependencies.
