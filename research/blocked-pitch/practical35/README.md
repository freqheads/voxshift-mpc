# Practical35 historical protocol archive

These are the exact VoxShift-specific sources for the completed practical35
experiment. They preserve the original machine paths and source declarations;
they are historical recipes rather than a portable rerun kit. External SDK,
plugin libraries, shared runtime headers and Python environments are not copied.
The archived recipes grant no device authority.

`native/` retains `practical35.py`, `lifecycle35_probe.cpp` and
`audit_native35.py`. `device/` retains the exact adapter, process guard, source
policy, original source freeze and its original README. That nested README
describes its source-preparation checkpoint. It is retained unchanged so the
original four-file source freeze remains verifiable.

The [source manifest](source-manifest35.json) maps original and retained hashes.
DSP Lab tools are separately identified by commit
`7d065ec6b8f28619195fbdfe679d56204a999109`; the compiled candidate runtime remains
`f3918c06f135b2a4a621f492a584627b6115c55f`. The SDK32 baseline uses its recorded
runtime30 library. No dependency pin or runtime implementation is changed here.

The [raw metadata manifest](../../../evidence/blocked-pitch/practical35/raw/capture-metadata-manifest35.json)
maps all sixty native and sixty device probe metadata files to two lossless
archives, with original/member/archive SHA-256 hashes and byte/row counts.
Every row, control checkpoint and FP record is retained as its original JSON
bytes. Both execution targets use the same probe schema; explicit archive
groups and local execution-record hashes preserve the origin distinction.
Archive members contain metadata and no audio.

The native files are two unpaced output-oracle runs per role/case. Device files
contain one ARM-own unpaced output oracle and one paced observation per
role/case. Unpaced output oracles retain operation clocks; they do not represent
elapsed idle. The frozen probe buffers in-progress rows until completion.
The exact protocol and this limitation remain in the source.

Detailed installation and coordination records remain local. The separate
[installation export](../../../evidence/blocked-pitch/practical35/installation-summary35.json)
contains only the requested verification facts and source-record hashes.
Orchestration wrappers, remote execution inventories, releases, owner/window
records, credentials, private recordings, binaries and environments are omitted.
Final findings and status interpretation are maintained separately by the root
coordinator. No archived command was executed during retention.

The later local-only phase analysis is retained at
[`analysis/analyze35.py`](analysis/analyze35.py). Its separate
[export identity record](../../../evidence/blocked-pitch/practical35/analysis-export35.json)
binds the exact source and compact derived results; it does not change the
original eight protocol sources or their source manifest. Raw callback data
remain in the lossless metadata archives rather than duplicated in that compact
export. The [current interpretation](../../../docs/ROLLING_PRACTICAL35.md)
keeps timing and user-assisted listening acceptance separate.
