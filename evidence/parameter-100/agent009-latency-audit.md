# Agent009 latency and tail audit

Own-source static audit only: no hosting, audio, reference/private/heldout access, build, installation, or existing source/runtime/framework edits. DSP Lab `63643e8aa908042e96864ad5cbc1815e4a34211c` supplied hashes. This is not audio qualification.

No in-domain arithmetic or dry/neutral-fallback indexing defect was found. The prepared delays are:

| Rate Hz | C006 samples / ms | C006 extra fallback delay | C007 samples / ms | C007 extra fallback delay |
| --- | ---: | ---: | ---: | ---: |
| 8000 | 2048 / 256.000 | 0 | 2048 / 256.000 | 0 |
| 44100 | 2048 / 46.440 | 0 | 3764 / 85.351 | 1716 |
| 48000 | 2048 / 42.667 | 0 | 4096 / 85.333 | 2048 |
| 96000 | 4096 / 42.667 | 2048 | 8192 / 85.333 | 6144 |
| 192000 | 8192 / 42.667 | 6144 | 16384 / 85.333 | 14336 |

At tick n, input is written before reads. Dry is x[n-D]. Fallback is legacy output at k=n-(D-2048). In the neutral STFT identity path, a frame ending before k places sample k-2048 at output k: the N=2048 sample delay plus the explicit D-N delay gives x[n-D]. Frame/hop ordering therefore adds no hidden extra hop. Grains use t=n-D, but each reads q=a+F(t-s), so nominal cursor alignment does not establish identical waveform phase or wet impulse delay. Unity P=F=1 since reset is the special a=s, q=t case.

For Smax=2sr/65 (C006), G=2sr/65+1 (C007), and A=sr/65+1, the checks are D>=Smax+4 or D>=2G+5, and H>=ceil(D+A+Smax+4)+1. All five rates pass; the largest sufficient H is 17,060 for C006 and 25,253 for C007, below 32,768. Exact rows and margins are in the JSON.

Findings and limits:

- **L002:** Reported D is the source cursor/dry delay, not a measured impulse peak or universal wet group delay. For grains q=a+F*(t-s), hence q-t=-(s-a)+(F-1)*(t-s); only unity P=F=1 since reset ensures a=s and q=t. Transformed STFT and switched paths need independent impulse/content timing measurements. No impulse was rendered in this audit.
- **L003:** Constructor metadata initially reports N=2048 for both candidates. Generated prepare calls setLatency(engine_.latency()); SDK updates info and AEffect.initialDelay and requests audioMasterIOChanged. Latency must be observed after prepare/resume and after rate changes; a pre-prepare read is insufficient for rates where D differs. Host acceptance was not tested.
- **L004:** Generated tailSamples=0 is SDK unknown tail, not zero samples and not no-tail (the SDK uses 1 for no-tail). It reaches effGetTailSize unchanged. A finite grains-only bound would omit fallback/delays and the DC blocker: dc[n]=driven[n]-driven[n-1]+r*dc[n-1], r=exp(-2*pi*10/sr), contributes for nonzero Drive and has no exact finite mathematical decay cutoff. Unknown is honest but does not give a host a finite flush duration.
- **L005:** A qualified-to-unqualified transition sets grainMix to zero immediately; only entry fades over the 10 ms one-pole. Therefore aligned delays alone do not ensure waveform continuity: when grain and fallback differ, losing qualification can create a step. This is a possible source-level discontinuity, not an observed audible defect.
- **L006:** Static signal delay alignment does not prove automation alignment: grains retain birth P/F, legacy pitch/formant are frame-smoothed then delayed D-N, and outer Drive/Mix/Gain/Bypass are smoothed at current tick n. Plugin controls are snapshotted once per process block. Rate/block/event and fallback-transition timing remain unqualified.
- **L007:** The fixed 2048-sample floor makes both candidates 256 ms at 8 kHz. At 48-192 kHz C006 is 42.667 ms and C007 is 85.333 ms; C007 at 44.1 kHz rounds to 3764 samples / 85.351 ms. This is an explicit design cost, not a hidden arithmetic error.

Key source locations: C006 template lines 184-193, 214, 235-256; C007 template lines 229-241, 262, 283-304; legacy `VoiceEngine.h` lines 241-249, 272, 294-295, 358-370; generation glue `parameter100_native.py` lines 87-90 and `parameter100_support.py` lines 78-84; SDK `mpc_plugin.h` lines 308-309, 537-541, 1054, 1096.

Reproduce the integer/rational delay and history calculations without rendering audio:

```python
from fractions import Fraction as Q
from math import ceil
for sr in (8000, 44100, 48000, 96000, 192000):
    A = Q(sr, 65) + 1
    for name, scale, extra in (("C006",2048,0),("C007",4096,1)):
        D = max(2048, ceil(Q(scale*sr,48000)))
        S = Q(2*sr,65) + extra
        lower = S+4 if name=="C006" else 2*S+5
        H = ceil(D+A+S+4)+1
        assert D >= lower and H <= 32768
        print(sr, name, D, 1000*D/sr, D-2048, H)
```

Exact audited source SHA-256 hashes (also machine-readable in JSON):

- `comparison/parameter100_native.py`: `a69806439db737c782cfa32abc06ad0eee08542c80d394a2cb9f545cbefca2ef`
- `comparison/parameter100_support.py`: `ef6ece21b14ab490eb9c75254c849b8e5ff46d5c21ea330956e3f6083a33ae39`
- `comparison/native_templates/Parameter100Engine.h`: `e877f88575e6a4e9a44aa47a09c377524e0bdc3184cddc876bad73b8791b4ec0`
- `comparison/native_templates/Parameter100AdaptiveEngine.h`: `52403066d415502786eba8389b12bfda76a33713b2ac9ff553656c640accb71b`
- `plugins/VoxShift/src/VoiceEngine.h`: `687d600afdebb6bca05bccfdc5db92226320a10b945b5d81f683451d7345dfed`
- `plugins/VoxShift/src/VoxShift.cpp`: `158f1a3b104015ebe899172797d2fa5c63932ab788e75181f4a1d7bf1e22cfb5`
- `framework/mpc_plugin.h`: `66855a26332c98e69d9e340c9f2a5d95cb2e5a394c3f034e8aae80f0795de782`
- `requirements-dsp-lab.txt`: `e2cb3244fa00dc3eb1669dba17b6d2e26498d5993033f22eb7ffb5f141ab0d16`
- `evidence/parameter-100/agent005-clock-support-contract.md`: `a1f506a9dd28b0c2be06d9ff98f317551b395cd7b3b1fc9c597dcb351796ecc3`
