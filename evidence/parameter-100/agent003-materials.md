# Parameter-100 material reservation — agent003

Prepared four development excerpts and reserved four heldout excerpts. Every
file is an unnormalized, finite 48 kHz stereo float32 two-second body, with
original leading silence preserved. No plugin was loaded or output inspected.

The development inputs D001–D004 come from four previously used collection
groups and exactly match prior prepared samples. All F100–F500 material is now
development. Under the prospective [protocol v2](protocol-v2.json), all four
already-selected inputs are equally weighted primary development material.
Before any target capture, root amended the earlier D001/D002-primary and
D003/D004-secondary designation; that original designation remains recorded in
the scalar report. No source, private manifest or prepared audio changed. The
natural feature window covers each complete fixed two-second body.
D002 is deliberately retained as a sparse quiet/onset case: 166 of its 200
ten-millisecond windows are exactly zero. Its low periodicity coverage must not
be presented as a melodic test success. All four were characterized without
reselection; alternative periodicity minima remain available privately.

The heldout inputs occupy four metadata-defined kit/song directory groups in
**one** previously unused collection directory. Nine filename-eligible sources
were available in that collection; four unused collections were not available.
Root approved this allocation before any new source header or waveform read.
One source was selected per directory group in stable metadata order. This is
one conservative broad collection group, not four established independent
singers, recording sessions, underlying libraries or statistical replicates.
Dry/lead labels do not verify clean monophony or absence of previous processing.

The two legacy originals recorded only by basename were located by metadata
search and matched their old whole-file hashes. Exclusion checks include all
30 identified historical originals and 40 historical prepared records, with
whole-file, raw/canonical decoded-PCM and prepared-excerpt checks. No heldout
identity overlap was found. Every source and historical record remained
unchanged. Underlying studio/library provenance is still unverified.

All eight selected sources were 44.1 kHz stereo. Preparation used shared DSP Lab
PCM/audio/provenance APIs and the fixed standard polyphase conversion to
48 kHz (`kaiser`, 5.0; constant-zero padding), followed by float32 conversion.
No gain, fades, activity search, source edits or post-selection replacements
were applied. The harness supplies its declared preroll/tail. Each write had an
exact reread; a second terminal pass and a separate process verified all eight
prepared files and original identities. Standard non-data WAV chunk warnings
were retained privately. The complete attempt succeeded once.

Development manifest, available to root:
`/private/tmp/voxshift-p100-private/development/manifest.json`.

Heldout manifest, **do not open until exact finalists, source/build/native
artifacts, runtime, harness and protocol are frozen**:
`/private/tmp/voxshift-p100-private/heldout/manifest.json`.
Its directory and files are read-only. Source names, identities, individual
audio hashes and audio stay outside Git and messages. The public
[scalar metadata](agent003-materials.json) binds both manifests by aggregate
digest and records the grouping assumptions, all preparation checks and limits.

This task establishes input preparation and reservation only. It supplies no
plugin comparison, perceived-pitch, listening, sonic-equivalence or hardware
verdict, and changes no old source/report/runtime or installed plugin.
