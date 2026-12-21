# Agent037: Drive compensation audit

Recommendation: retain neutral unity and treat C035-r2 as unselected. Its relative Drive law is useful; improved taper does not establish improved absolute level.

At D220 Drive50 / input peak -30 dBFS, actual H1 gains (LAB / baseline / C035-r2) are +5.895256 / +5.797320 / +8.488999 dB. Relative to each processor's own Drive0 they are +8.602973 / +5.797319 / +8.488998 dB. Thus relative error improves -2.805654→-0.113974 dB while absolute error worsens -0.097936→+2.593743 dB. The baseline's apparent absolute match partly cancels its incorrect Drive increment against its +2.707717 dB neutral offset. Algebraically, absolute error = Drive-increment error + native-minus-LAB neutral error; these are different objectives.

Across18 nonzero D220 cases the increment RMS error improves2.560825→0.588482 dB, yet absolute H1 improves in only4 and worsens in14; all21-case absolute RMS changes2.667745→2.596945 dB. At Drive0 native H1 is within0.000001 dB of unity while LAB gain is -2.707717/-2.706190/-2.742092 dB at -30/-18/-6 dBFS. Preserve unity: do not apply a reference pad or manufacture reference startup noise.

Safe prospective law: retain the measured common small-signal target G(d)=10^(17.2*d/20), G(0)=1, and separate finite-amplitude saturation/compression normalization from it. Any added output compensation must be continuous, depend only on Drive, satisfy c(0)=1, and be judged with both signed absolute and Drive-relative levels across all retained inputs. No per-input/level lookup or gain fit. The present evidence does not select another compensation curve. A common scalar cannot repair H2/H1: at Drive100/-6, C035-r2 H2 is -44.56 dBc versus LAB -22.17; its faster recovery also remains a regression. Keep all four natural anchors including quiet D002 visible; Drive50 absolute RMS worsens for every anchor despite shape improvements.

029/030 are preparation/descriptor evidence. 035-r2 analytic reports are historical source-only predictions; conclusions above use036's actual44-output native validation, not those predictions. No sonic/listening, alias, true-peak or CPU acceptance follows.

SHA256 links:
- `agent029-drive-preparation.json`: `7f31ed6637b551b3fe99c16b23a38d606bde9b34a78c7d18b7a3ccdce1cff379`
- `agent030-compression-preparation.json`: `ca23d45c97944a4e881853ba3a21d3da6f99c42423434912367d32beedeb1c27`
- `agent035-r2-summary.json`: `e6f88a29e3a57f01faf5bd5c0d98530291bba5223c88b8caea029e3e101e52b2`
- `agent036-c035-validation.json`: `541217b245899900165487bfb8be44fb1d4295428836095043f1da0c12179bcb`

Both actual baseline/candidate report hashes match036; all6 analysis-source links in036 and both candidate source links in035-r2-build match their recorded hashes. Aggregate SHA256 of those10 verified recorded digests (newline joined, report pair first) is `04f10d81e89e12b22baf904b843bc7e85def7a9d4ef2505aab1b3713685fb210`. No PCM, private manifests, new renders, tests or source changes.
