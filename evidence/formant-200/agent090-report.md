# Stereo routing functional measurements

Synthetic functional routing measurements only; no natural-audio fidelity, reference equivalence, or listening acceptance inference.

48 kHz; block 128; fresh instance per render; formant -12, -3, 0, +3, +12. 96,000 frames with 12,000 leading/trailing zeros and 480-frame active ramps. No alignment, fitted gain, normalization or latency compensation. Each binary/formant has a matched fresh zero-input startup baseline subtracted.

| Binary | Formant | Max silent raw RMS | Max silent corrected RMS | Max left response change / L-only RMS | Peak | Finite | >1 samples |
|---|---:|---:|---:|---:|---:|---|---:|
| C069 | -12 | 0.00136988 | 0 | 0.0551158 | 0.180471 | True | 0 |
| C069 | -3 | 0.00136988 | 0 | 0.00123431 | 0.196079 | True | 0 |
| C069 | +0 | 0.00136988 | 0 | 0 | 0.212869 | True | 0 |
| C069 | +3 | 0.00136988 | 0 | 0.00255877 | 0.242282 | True | 0 |
| C069 | +12 | 0.00136988 | 0 | 0.00619614 | 0.261292 | True | 0 |
| C057 | -12 | 0.00136988 | 0 | 0.0556329 | 0.180471 | True | 0 |
| C057 | -3 | 0.00136988 | 0 | 0.00123026 | 0.196079 | True | 0 |
| C057 | +0 | 0.00136988 | 0 | 0 | 0.212869 | True | 0 |
| C057 | +3 | 0.00136988 | 0 | 0.00255096 | 0.242282 | True | 0 |
| C057 | +12 | 0.00136988 | 0 | 0.00593617 | 0.261292 | True | 0 |
| C053 | -12 | 0.00136988 | 0 | 0.0177932 | 0.180471 | True | 0 |
| C053 | -3 | 0.00136988 | 0 | 0.00152336 | 0.196079 | True | 0 |
| C053 | +0 | 0.00136988 | 0 | 0 | 0.212869 | True | 0 |
| C053 | +3 | 0.00136988 | 0 | 0.0030568 | 0.242282 | True | 0 |
| C053 | +12 | 0.00136988 | 0 | 0.006705 | 0.261292 | True | 0 |
| B088 | -12 | 0.00136988 | 0 | 0.0768672 | 0.180471 | True | 0 |
| B088 | -3 | 0.00136988 | 0 | 0.00134119 | 0.196079 | True | 0 |
| B088 | +0 | 0.00136988 | 0 | 0 | 0.212869 | True | 0 |
| B088 | +3 | 0.00136988 | 0 | 0.00234034 | 0.242282 | True | 0 |
| B088 | +12 | 0.00136988 | 0 | 0.00420669 | 0.261292 | True | 0 |
| original | -12 | 0 | 0 | 0.512358 | 0.328349 | True | 0 |
| original | -3 | 0 | 0 | 0.0323133 | 0.322154 | True | 0 |
| original | +0 | 0 | 0 | 0 | 0.339539 | True | 0 |
| original | +3 | 0 | 0 | 0.0329298 | 0.330964 | True | 0 |
| original | +12 | 0 | 0 | 0.150199 | 0.319471 | True | 0 |

Right-channel variation can change left-channel output even without silent-channel signal leakage. These are measured behavioral baselines; no channel-independence acceptance threshold is asserted. Per-channel peak/RMS/DC, overs, raw/baseline-subtracted metrics, input/output/binary hashes and full settings/readback are retained in report.json.

Renders: 225. All final binary hashes verified: True.
