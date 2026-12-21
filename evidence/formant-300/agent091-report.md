# Stereo routing functional measurements

Synthetic functional routing measurements only; no natural-audio fidelity, reference equivalence, or listening acceptance inference.

48 kHz; block 128; fresh instance per render; formant -12, -3, 0, +3, +12. 96,000 frames with 12,000 leading/trailing zeros and 480-frame active ramps. No alignment, fitted gain, normalization or latency compensation. Each binary/formant has a matched fresh zero-input startup baseline subtracted.

| Binary | Formant | Max silent raw RMS | Max silent corrected RMS | Max left response change / L-only RMS | Peak | Finite | >1 samples |
|---|---:|---:|---:|---:|---:|---|---:|
| P001 | -12 | 0.00136988 | 0 | 0.076847 | 0.180471 | True | 0 |
| P001 | -3 | 0.00136988 | 0 | 0.00133306 | 0.196079 | True | 0 |
| P001 | +0 | 0.00136988 | 0 | 0 | 0.212869 | True | 0 |
| P001 | +3 | 0.00136988 | 0 | 0.002347 | 0.242282 | True | 0 |
| P001 | +12 | 0.00136988 | 0 | 0.00422748 | 0.261292 | True | 0 |
| P002 | -12 | 0.00136988 | 0 | 0.0766801 | 0.180471 | True | 0 |
| P002 | -3 | 0.00136988 | 0 | 0.00132227 | 0.196079 | True | 0 |
| P002 | +0 | 0.00136988 | 0 | 0 | 0.212869 | True | 0 |
| P002 | +3 | 0.00136988 | 0 | 0.00234985 | 0.242282 | True | 0 |
| P002 | +12 | 0.00136988 | 0 | 0.00427524 | 0.261292 | True | 0 |
| original | -12 | 0 | 0 | 0.512358 | 0.328349 | True | 0 |
| original | -3 | 0 | 0 | 0.0323133 | 0.322154 | True | 0 |
| original | +0 | 0 | 0 | 0 | 0.339539 | True | 0 |
| original | +3 | 0 | 0 | 0.0329298 | 0.330964 | True | 0 |
| original | +12 | 0 | 0 | 0.150199 | 0.319471 | True | 0 |
| B088 | -12 | 0.00136988 | 0 | 0.0768672 | 0.180471 | True | 0 |
| B088 | -3 | 0.00136988 | 0 | 0.00134119 | 0.196079 | True | 0 |
| B088 | +0 | 0.00136988 | 0 | 0 | 0.212869 | True | 0 |
| B088 | +3 | 0.00136988 | 0 | 0.00234034 | 0.242282 | True | 0 |
| B088 | +12 | 0.00136988 | 0 | 0.00420669 | 0.261292 | True | 0 |

Right-channel variation can change left-channel output even without silent-channel signal leakage. These are measured behavioral baselines; no channel-independence acceptance threshold is asserted. Per-channel peak/RMS/DC, overs, raw/baseline-subtracted metrics, input/output/binary hashes and full settings/readback are retained in report.json.

Renders: 180. All final binary hashes verified: True.
