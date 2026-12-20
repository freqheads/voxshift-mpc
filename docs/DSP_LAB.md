# VoxShift experiment tools and DSP Lab

[FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab) provides the shared
experiment infrastructure for the FreqHeads plugins. Its
[user guide](https://github.com/freqheads/dsp-lab/blob/main/docs/USAGE.md),
[build/install guide](https://github.com/freqheads/dsp-lab/blob/main/docs/BUILD_INSTALL.md),
and [developer guide](https://github.com/freqheads/dsp-lab/blob/main/docs/DEVELOPING.md)
explain the common tools and how to contribute.

## Install the experiment tools

Run these commands from this repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dsp-lab.txt
python -m dsp_lab --version
```

Use `.venv\Scripts\Activate.ps1` to activate on Windows. Use this same Python
for tests and experiments. The requirements file pins a full DSP Lab commit;
updating shared `main` does not change a capture's selected implementation.
DSP Lab itself requires no C++ build. Native renderers still use this plugin's
own compiler/SDK instructions. Released MPC/DAW plugin installation does not
require DSP Lab.

## Start an experiment

VoxShift currently has no DSP implementation, build system, installable plugin,
or existing experiment suite. This integration establishes shared tools for
future work:

```sh
dsp-lab probes focus-v1 build/probes --name tone_1000_-12
dsp-lab compare build/probes/tone_1000_-12.wav build/probes/tone_1000_-12.wav \
  --format float32 --output build/self-check.json
```

The fixture profile name identifies its original stimulus definition; using it
does not impose Focus's controls or DSP model on VoxShift. Future VoxShift
experiments should keep their parameter mappings, native renderer adapters,
hypotheses, and tolerances here while importing shared mechanisms from DSP Lab.
For host capture, additionally install `python -m pip install 'pedalboard==0.9.26'`
alongside the already pinned DSP Lab installation.

## Reproducibility and contributing

Keep generated audio local and record capture settings, input/reference/native
binary hashes, source commits, rate/block, reset, and latency behavior. Existing
archived experiments remain associated with their original source revisions.
Do not replace old evidence when upgrading the tooling.

Common host, I/O, metrics, scheduling, provenance, or inspection improvements
belong in DSP Lab. Plugin DSP, parameter semantics, and acceptance criteria
belong here. Validate a shared change, publish its commit, then update
`requirements-dsp-lab.txt` and run the affected tests. The DSP Lab developer
guide describes this process.
