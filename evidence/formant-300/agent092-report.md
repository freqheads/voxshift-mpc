# F300 live transitions and history measurements

Four exact binaries, 48 kHz / 128 frames. All audio stayed in memory. Formant reversals and Pitch/Link/Mode/Bypass/Mix transitions ran on continuous deterministic stereo harmonic input. A separate one-second signal/four-second silence/one-second resume tested history recovery. No source tuning or reserved/reference/vendor access.

| Binary | Finite | Fresh repeat exact | Peak | Max adjacent step | Suspend/resume equals fresh |
|---|---|---|---:|---:|---|
| P001 | True | True | 0.24170069 | 0.22671315 | True |
| P002 | True | True | 0.23880479 | 0.30278978 | True |
| original | True | True | 0.32425356 | 0.077605173 | True |
| B088 | True | True | 0.2436296 | 0.17291907 | True |

Finite-output and fresh replay gates passed: True. All binary/source/helper hashes remained unchanged. Suspend/resume differences are retained as observed host-lifecycle behavior, not silently classified as a reset guarantee. Event boundary steps and readbacks are in JSON. These functional diagnostics do not establish reference fidelity, sonic continuity, listening acceptance or hardware qualification.
