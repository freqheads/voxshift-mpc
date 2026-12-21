# F400 native transitions, reset and history

S003, S007 and R067 each completed the unchanged, predeclared 32-acquisition native gate once: 96 acquisitions at 48 kHz / 128 frames. All outputs and prefixes were finite; explicit controls/readbacks, named fresh replays, mains-off/on reset against fresh output, edited-preset chunk restoration and fresh-state output comparisons passed. All 22 tracked identities and exact finalist source/binary maps remained unchanged.

One continuous instance traversed `0,-12,+12,0,-3,+3,0,+12,-12,0,+3,-3,0`. Each of the five formants also received 0.128-, 1.024- and 4.096-second silence gaps with re-acquisition. No warmup, startup or tail was discarded. DSP Lab supplied float32 child transport, signal/RMS/dB primitives, workspaces and provenance; existing own-plugin ABI helpers supplied lifecycle/process/chunk semantics.

| Exact binary | Finite / replay / reset / state | Peak | Whole max adjacent step | Max exact event step | Max event-neighborhood step |
|---|---|---:|---:|---:|---:|
| S003 | Pass | 0.247817874 | 0.157184027 | 0.0167506412 | 0.0458344202 |
| S007 | Pass | 0.254200548 | 0.170904301 | 0.0167506412 | 0.0479172838 |
| R067 | Pass | 0.243884653 | 0.147349052 | 0.0167508684 | 0.0468102526 |

All 96 acquisitions reported 2,417 samples of latency. Agent089 separately measured a 2,419-sample neutral wet peak for each exact finalist and B088; Agent092 applied no compensation and performed no calibration render. The 2,048-frame startup observation window is not a latency assertion.

All three transition recipes first produced nonzero output at frame 34, with the same first-2,048-frame peak of 0.0061547603. After each 4.096-second silent gap, the last-4,096-frame peak was 0.0000017783607 at every formant. Trailing-window peaks ranged from 0.0000033568531 to 0.0000072112562. These inherited startup/tail observations and every per-event/gap/re-acquisition value remain in JSON; no audibility or quality verdict is inferred.

Mains-off/on matched fresh output byte-for-byte at -12/-3/0/+3/+12. Aged-instance chunk restoration matched fresh chunk restoration and fresh reset controls exactly. Edited program 3, all eleven normalized values and immediate chunk bytes restored exactly. Restored output differed from uninterrupted continuation, consistent with the own SDK resetting audio history on the first process after state load.

Preflight-001 remains incomplete: a mistaken 1,000 ms parent timeout interrupted original testing after two finite, identical transition acquisitions. It was not rerun or replaced and has no complete-original gate pass. The independent first B088 preflight completed its 32 acquisitions. The original checkpoint prose incorrectly said B088 reported 2,048; the original Markdown/hash and checkpoint JSON are preserved, and a separate correction records the existing 2,417-sample metadata in all 32 B088 acquisitions. No rerender was used for that correction.

The JSON retains exact identities, complete native scalar results, control/input audits, failures/interruption, unchanged script/plan hashes and correction provenance. Functional scope only: no sonic-equivalence, listening, hardware, deployment or promotion claim. No private F400 or vendor audio/binary access, tuning, installation or publication.
