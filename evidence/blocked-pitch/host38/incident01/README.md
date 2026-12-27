# Host38 load-crash incident and recovery

**USER-REPORTED LOAD CRASH — UNSAFE AND UNQUALIFIED.** The user reported two MPC crashes while loading Host38. Root cause remains undetermined, and the primary trial remains on hold. No Host38 hardware, deadline, zero-miss, listening or production pass is supported.

The original package has been restored: all 535 remote file SHA256/size identities and both original ARM libraries match the previous package. After fresh saved-project confirmation, the supported app restart succeeded; doctor/list returned zero and the service was active/running with zero recorded service restarts at the health snapshot. See [recovery-summary.json](recovery-summary.json). The diagnostic was not reinstalled.

The failed candidate, code/source archives, rollback and remaining forensic/SDK evidence are preserved. incident-template.json separates known reported and recovery facts from unfilled event/project/instance details. Recovery checks establish the reported restoration snapshot, not the crash cause or long-term runtime/audio acceptance. Raw private logs, hardware/process identifiers and cross-chat records remain outside this public summary. This update changed only incident/deployment documentation and made no device, DSP-source, build or Git operation.
