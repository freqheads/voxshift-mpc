# C043 Robot target amendment

The verified original P100 baseline remains unchanged, as does protocol-v2.json.
This prospective implementation amendment changes Robot's voiced output target
from MIDI 72 plus Pitch to MIDI 60 plus Pitch (A440 tuning). The independent
baseline CSTEP spectra show reference primitive families near 261 Hz at Pitch 0
and 392 Hz at Pitch +7; the original native source targets their octave doubles.
Transpose and Quantize keep their original source laws and control mappings.

Root explicitly authorized this one-constant production source correction and
an isolated SDK Builder build. No new audio capture is authorized by the build
script. The eleven-parameter ABI, serialized state, preset names and indices,
tracking, smoothing, fallback behavior and analysis thresholds remain unchanged.
The inherited historical preset label is not changed by this amendment.

Functional acceptance still requires a separately authorized native capture
of this exact build at both Pitch contexts and all three Mode settings. A source
check or synthetic policy calibration does not establish audible behavior.
The existing strict stationary pitch-family policy and unresolved cases are
retained; no threshold is changed to favor this correction. Reference similarity
and listening acceptance remain distinct claims.
