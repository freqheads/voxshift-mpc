# Controlled profiler lifecycle observations

The [summary](summary.json) and [retention manifest](retention.json) preserve all original attempts byte-for-byte. [SHA256SUMS](SHA256SUMS) lists the 37 original source/text/scalar payloads. Historical temporary paths in receipts identify where each attempt ran; this directory retains the complete useful records.

Baseline04 and candidate02 each contain the final eight controlled cases. Earlier six-case comparison checkpoints and the initial compile failure remain separate. The expected unsupported active-scope destruction exits 86 through an immediate terminate marker with cores disabled; it is not a supported-host pass or a fix claim. Startup timeout, later setup exception, and caller-side thread-construction allocation failures retain their distinct event accounting.

The fixtures call the profiler only: no SDK/audio engine, device or CPU timing is exercised. Root owns separate actual-library loader and SDK-build evidence. These probes do not establish arbitrary concurrent destruction/dlclose safety or explain the earlier MPC crash.

All binaries and generated report workspaces were already removed by `audio_workspace`. The exact original owned text scratch is removed only after verified retention; [cleanup.json](cleanup.json) records the result. Live source, Git state, packages, environments, other evidence and device state remain outside cleanup.
