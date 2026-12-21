# Agent041: natural Drive tradeoff

Selection finding: retain C035-r2 unselected. Preserve its common taper/compression
direction for further work, but require absolute-level and even-harmonic recovery
alongside the natural-shape gains before selection. A neutral pad would violate
the preserved neutral law. Agent036's 44 actual native outputs supersede
agent035's historical source-only status; no additional acquisition occurred.

Equal-weight anonymous development anchors, original levels/full bodies; no
pooling by energy or exclusion of quiet D002. Fixed-neutral-time diagnostics:
shape profiles one band-level offset; signed RMS errors remain unfitted.
Values are baseline→C035-r2, dB; RMS is left/right, candidate minus LAB.

| Input | Drive | Shape RMS | Signed RMS L/R |
|---|---:|---:|---|
| D001 | 50 | 1.850→0.741 | -0.838/-0.838→+1.828/+1.828 |
| D002 | 50 | 3.947→2.304 | +2.637/+2.839→+3.619/+3.735 |
| D003 | 50 | 3.256→1.535 | -0.828/-0.885→+1.838/+1.822 |
| D004 | 50 | 1.982→1.224 | +1.001/+1.001→+2.649/+2.649 |
| D001 | 100 | 1.551→1.159 | +5.903/+5.903→+2.982/+2.982 |
| D002 | 100 | 1.797→1.060 | +5.905/+5.915→+2.858/+2.856 |
| D003 | 100 | 1.182→0.949 | +5.529/+5.515→+2.864/+2.864 |
| D004 | 100 | 1.711→1.061 | +6.913/+6.913→+3.244/+3.244 |

Shape improves 8/8; absolute RMS worsens 4/4 at50 and improves 4/4 at100,
with residual +2.856..3.244dB. Drive0 is unchanged; natural coverage is only
0/50/100. D002 fixed pitch pairs remain sparse (3/96 at50, 2/96 at100);
raw pairs are0/96 at both. Shape improvement establishes no pitch/listening pass.

Across 18 nonzero D220 sine cases, relative H1 RMS error improves2.561→0.588dB,
but absolute H1 worsens14/18; all21 absolute H1 RMS only2.668→2.597dB.
At100/-30, absolute H1 worsens+1.361→+2.003dB; H2 dBc worsens
-24.575→-26.913 versus LAB-24.830 despite nearly matching absolute H2.
At100/-6, H2 deficit worsens in both absolute level (-11.881→-19.458dB)
and ratio (-19.123→-22.388dB); H2 phase is unqualified. Natural-shape gains
therefore coexist with concrete sine failures. Faster recovery remains a gap.

Verified hashes (SHA256):
- Actual scalar `agent036-c035-validation.json`: `541217b245899900165487bfb8be44fb1d4295428836095043f1da0c12179bcb`.
- Baseline report: `b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3`.
- C035-r2 report: `1be8ae2cda45a32e5465feca22958986947c6292755102c3992d552227b8d8fd`.
All six agent036 analysis-source hashes and agent035-r2 summary→scalar/build
links plus both build source-file hashes match. Reports were hashed only;
analysis read public scalars, no PCM/private manifests/heldout. No tests or
source/runtime/build changes; no sonic identity, alias, CPU or acceptance claim.
