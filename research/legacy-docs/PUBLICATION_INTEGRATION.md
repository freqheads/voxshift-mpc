# Published measurement infrastructure and main integration

VoxShift now pins published DSP Lab commit
[`63643e8aa908042e96864ad5cbc1815e4a34211c`](https://github.com/freqheads/dsp-lab/commit/63643e8aa908042e96864ad5cbc1815e4a34211c).
This includes the shared target-independent YIN measurement, alternative-period
diagnostics, behavioral tests and API documentation. Normal installation through
`requirements-dsp-lab.txt` makes that API available without an editable checkout.

Research commit `362420a2c535efcdf962de97f2b9efb1541b99f1` was merged into
VoxShift main as `023705c138c7f091b7d4409d15a72deb1f793c3f`, including the F400
ancestry required by F500. The source, scalar evidence, direct installed-plugin
signal measurements, plots and documentation are included. This integration
does not select a research engine as the production DSP or install a plugin.
The [signal-behavior guide](SIGNAL_BEHAVIOR.md) records the measured isolated
control behavior, combined-setting limits and headroom observations.

Historical reports retain the status and identities that applied when their
experiments ran. Their references to an unpublished patch, staged-only delivery,
the older `ca4c8fa5` pin and the exact V3 environment are historical facts.
The subsequent request to merge and push superseded the staged-only delivery
instruction; the user authorized unsigned commits for this publication.
No historical report, criterion, audio capture, source seal or frozen research
pin was rewritten to imply that the published commit was used earlier.

The current pin was updated only in the main checkout. The original research
worktree and its frozen requirements remain intact. Its 132 frozen checkout
files, execution seal and V3 runtime binding were independently checked, as were
the installed plugin bundle and the absence of production-DSP changes. The
published DSP Lab runtime resources match the measured experimental package;
fresh dependency installation is a separate environment, not a replacement for
the captured V3 environment.

Verification results, source identities and the noneditable Git-install origin
are recorded in the [publication verification record](../../evidence/integration/publication.json).
Run new experiments with newly declared output paths and provenance. Historical
seals bind their original absolute artifact paths and exact runtime; a new
dependency pin does not make a new environment interchangeable with them.

For a new development environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-voxshift.txt -r requirements-dsp-lab.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m unittest discover -s mpc-skin/tests -v
```

Native builds additionally use `requirements-build.txt` and the documented SDK
toolchain. Released plugin installations do not require DSP Lab.
