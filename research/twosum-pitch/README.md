# Deferred SoA TwoSum pitch study

This source snapshot binds the optional selector-4 candidate to published DSP Lab
`a565afbbbfeeaeebe193451c12f1a19dc6deb69a` (dev29). Generic arithmetic,
transport, metrics, temporary audio and timing remain in DSP Lab. The ordinary
plugin default is unchanged. See [the current API guide](../../docs/TWOSUM_PITCH_BACKEND.md).

`candidate.patch` reconstructs the two changed consumer headers from the Git
commit recorded in `source-reconstruction.json`. The 14-file source maps and
59 shared-header hashes are retained; no shared implementation is vendored.
`recipes/` contains exact source-bound research commands and fixtures. Its
blocked preparers are historical drafting records and must not be run.
Historical absolute paths require explicit source-bound restaging before replay.

The [evidence](../../evidence/twosum-pitch/REPORT.md) separates completed Mac
preflights, compatibility checks, target builds and the failed target callback screen.
Complete raw synthetic metadata stays local under the retained hash index.
No recording, decoded private hash, audio, binary, environment or cache is
included. The later private-vocal comparison has a separate local-only record.
