# Device34 stopped-cohort recipes

This archive retains the first actual device callback study and its
[evidence](../../../evidence/blocked-pitch/device34/). It stopped under the
original prospective rule after six alternating pairs of the first case.
CPU admission is false. No complete-cohort admission or retry was performed.

The capture recipes compose DSP Lab transport, clocks, signals, provenance,
quality and workspace APIs. The candidate runtime is DSP Lab
`f3918c06f135b2a4a621f492a584627b6115c55f` (`1.2.0.dev32`); capture tooling is
separately pinned to `9907517c53538c7f931437ab9368131868d1fe37`
(`1.2.0.dev31`). SDK32 selector5/runtime30 is the paired baseline; SDK34
selector6 uses `BlockedRollingYin8`. Shared runtime and SDK header bodies,
environments, binaries and audio are not vendored here.

`capture/README-source-checkpoint.md` is the unchanged historical source-stage
README. Its pending/future statements describe that checkpoint, before the
completed evidence was bound and executed. The current result is described in
the evidence README and final receipts. Archived absolute paths identify the
historical local inputs; they do not make this a self-contained capture kit or
grant new device authority.

`retain_device34.py` performs metadata retention only. It reuses the existing
qualification34 public filters and quality compactors with DSP Lab provenance
and an owned staging workspace. It requires fresh destinations and never
invokes a host, renderer, compiler, network, Git, device or admission command.
The completed retention used:

```sh
/private/tmp/voxshift-snapshot32-tools31-env/bin/python -B \
  research/blocked-pitch/device34/retain_device34.py
```

The retained packet can be checked independently of temporary acquisition
files using the same interpreter and `--verify`. Verification rehashes exported
files, recomputes every pooled wall/process-CPU statistic and original gate
from all 27,480 exact timed rows, checks the lossless untimed templates and
scans the retained text. It does not rerun an experiment.

```sh
/private/tmp/voxshift-snapshot32-tools31-env/bin/python -B \
  research/blocked-pitch/device34/retain_device34.py --verify
```

The [publication map](publication-map.json) and evidence retention index record
original/exported hashes, bytes and transformations. No existing
qualification34 index or composition is changed. Authorization, START, claim
and coordination contents remain local; only their recorded hashes are kept.
