# F400: formant tracker and retained phase

This fourth 100-agent round measures isolated-formant fidelity to the installed
Little AlterBoy 5.5.4.18982 VST3. It produced new opt-in native models and a
source-attested comparison, not a sonic-identity or release claim. The production
processor and installed MPC plugin are unchanged.

No finalist passes the new reserved qualification. S003 improves both mean
components against B088, but fails the individual-case guard. B088 remains the
research incumbent; the released algorithm remains the production default.

## What the normal audio interface revealed

Thirty declared reference/candidate diagnostic pairs, including four exact
repeat controls, show that Little AlterBoy retains harmonic phase history after
125/500 Hz conditioning and 20–160 ms silent gaps even when the later 250 Hz
input samples are identical. B088 largely converges instead. The independent
[mechanism audit](../../evidence/formant-400/agent086-report.md) checked 2,832
properties and reproduced the harmonic projections.

This supports investigating a persistent frequency-conditioned clock. It does
not identify the vendor equations, the initial phase, or a unique algorithm.
The [metadata review](../../evidence/formant-400/agent085-report.md) verified all
105 installed bundle files unchanged. Only readable metadata and normal licensed
audio I/O were used; no protected implementation was inspected or modified.

## Complete development results

All previously reserved F100/F200/F300 material is now development data. Each
new configuration processes the same 154 cases: 16 natural and six diagnostic
inputs at seven formants. The primary endpoint weights 96 natural nonzero
cases equally at 48 kHz/block 128. Pitch 0, Drive 0, Mix 100%, Link off,
Transpose, Output 0 dB and bypass off are explicit and checked.

The frozen R family contains 80 clock/tracker-hop/period-smoothing/voicing-hold
configurations. None improves both primary component means against B088.
Two declared adaptive amendments then produce 26 new S configurations testing
read advance, guarded zero-extension activation and reset-zero initial phase.
Four additional S declarations reuse exact R sources, binaries and recordings;
they are controls, not new experiments. Both amendments precede S output and
reserved access.

All 106 new configurations completed once: 16,324 native study cases. Six CSVs
retain 97,944 case/view/comparator rows, including original/B088/P001 absolute
components and every regression. All 26 S runs succeeded without audio capture
retries. Sixty-six configurations satisfy the development mixed-mean rule;
12 S configurations improve both B088 component means. Neither condition is
fresh qualification.

The [combined independent audit](../../evidence/formant-400/agent088-combined-audit.md)
reconciles every scalar export, source/native freeze and reused-control link.
Its corrected reader explicitly verifies all 616 retained control-case paths;
an initial reader treated their additional metadata field as a discrepancy.
That audit failure is preserved locally. It caused no audio rerender or changed
metric. Full expanded audit JSONs remain local; compact reports plus complete
CSVs preserve the published scalar evidence.

| Finalist | Declared selection role | Mean residual change | Mean spectral change | Mixed mean | Worst shifted component |
| --- | --- | ---: | ---: | ---: | ---: |
| S003 | Lowest primary mixed mean | −0.625973 dB | −0.170712 dB | −0.398343 dB | +3.378284 dB |
| S007 | Smallest worst shifted component | −0.048733 dB | −0.114844 dB | −0.081788 dB | +1.709642 dB |
| R067 | Lowest declared-subset phase error | −0.256601 dB | +0.155882 dB | −0.050360 dB | +4.532361 dB |

These development deltas are relative to B088 in the fixed-neutral-offset view.
Lower is better. The mixed arithmetic dB average has no perceptual-distance
meaning. All three retain individual development regressions above +1 dB.

The predeclared phase board measures the union of the eight best primary and
eight best worst-case eligible configurations: 13 distinct models here, plus
two separately labelled controls. All 150 native captures and all 240
condition-minus-baseline harmonic contrasts completed. R067 ties R068, R069
and S021 at 1.378958 rad mean absolute phase-contrast error; the frozen ID
tie-break selects R067. S003 scores 1.732136 rad. These remain substantial
errors and describe only this measured subset.

## Frozen new validation

The exact S003/S007/R067 sources, binary hashes, source/framework/SDK archives,
compiler front end/backend, SDK settings, runtime inventory, reference identity,
adapters, protocols and reserved-manifest identity were sealed before private
access. Independent public-only review checks archive membership as well as
hashes. A pre-access archive revision removes ancillary macOS AppleDouble
metadata; it changes no compiled source, binary, selection or comparison rule.
The original seal and archives remain local.

The reservation contains six stems from six previously unused collection/song
families plus two newly seeded diagnostics. Six collection labels do not
establish independent singers, sessions or underlying libraries. Natural inputs
use fixed first-two-second excerpts at their original levels and retain native
silence. No normalization, source fades or activity-based selection occurs.

Qualification requires both natural shifted component means strictly below
zero against both original and B088, and every natural shifted component
regression at or below +1 dB against each comparator. The primary set has
36 cases; neutral and diagnostic results remain separate. One measured neutral
offset applies to every setting; raw results remain available. There is no
gain, phase, polarity or per-case delay fitting, replacement or post-result
reselection.

One licensed reference campaign supplies both comparators and all three exact
finalists. Original and B088 each complete 56 cases plus impulse calibration;
each finalist then completes 56 cases against those unchanged references.
The unchanged wrapper/core and independent audit pass: 285 capture/calibration
pairs, 560 recomputed absolute views and 1,344 component deltas. No capture or
validation retry occurs. All source/runtime identities remain unchanged.

| Finalist | Comparator | Mean residual Δ | Mean spectral Δ | Worst residual Δ | Worst spectral Δ | Qualifies |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| S003 | Original | −4.691516 dB | −1.446098 dB | +1.951489 dB | +2.375993 dB | No |
| S003 | B088 | −1.375641 dB | −0.024859 dB | +3.671026 dB | +0.428598 dB | No |
| S007 | Original | −3.372891 dB | −1.402394 dB | +7.243888 dB | +2.450798 dB | No |
| S007 | B088 | −0.057016 dB | +0.018846 dB | +0.506461 dB | +0.444744 dB | No |
| R067 | Original | −4.242299 dB | −1.434030 dB | +1.488034 dB | +2.203798 dB | No |
| R067 | B088 | −0.926424 dB | −0.012791 dB | +3.193883 dB | +0.779062 dB | No |

S003's worst residual regression against B088 is `user-00/formant-m6`.
S007 satisfies the individual B088 guard here, but its mean spectral delta is
positive and its original-comparator case bounds fail. R067 also fails case
bounds. No average improvement, diagnostic phase score or listening preparation
overrides these failures. There is no post-validation replacement or promotion.

The [fresh scalar evidence](../../evidence/formant-400/fresh-validation.json) retains
every raw/fixed absolute component and comparator delta. The
[independent validation report](../../evidence/formant-400/agent096-report.md)
records complete calibration, readback and identity verification. Private
source paths, individual reserved input identities, execution metadata and audio
remain local. The historical `f300_source_attestation` report key comes from
the unchanged wrapper; its execution and sealed paths are F400.


## Functional and listening evidence

The gates remain separate properties; there is no global functional pass.

| Gate | Exact final execution | Outcome |
| --- | --- | --- |
| Neutral/dry/bypass/latency | 347 assertions, 135 captures | Pass; neutral and mapping outputs preserve B088 bytes |
| ABI/state compatibility | 400 cases across both comparators and three finalists | Compatibility passes; strict invalid-control/malformed-state safety fails |
| Stereo | 150 captures, 120 exact routing checks | Routing passes; 12 shifted acquisition-independence cases fail |
| Transitions/reset/history/state | 96 acquisitions | Pass; finite controls, exact replay, mains reset and chunk-state expectations |
| Rates/blocks/repeats | 800 renders | Pass; 400 repeat and 300 block-byte comparisons, 25 latency-consistency checks |
| Levels/onsets/tails | 300 captures | Pass for finite output, 150 exact repeat pairs and 2,400 readbacks; tail observations are descriptive |

Every finalist reports 2417 samples; its neutral wet impulse peaks at 2419 and
its dry/bypass paths at 2417. Original reports/measures 2048. The difference
between reported and measured delay remains explicit. Rate checks cover
32/44.1/48/88.2/96 kHz with blocks 1/37/128/512/1024; they do not establish
reference fidelity outside the 48 kHz study. Timing and RSS describe the whole
Python/host process under concurrent load, not isolated DSP, final process-life
memory, an MPC budget or hard realtime performance.

Strict invalid-control/state failures match both comparators: each binary has
ten failed NaN-control cases and sixteen malformed/nonfinite-state cases.
NaN Output/Drive/Mix can produce nonfinite audio; late rejection can partially
mutate state and some malformed states are accepted. Successful compatibility
roundtrips do not erase these safety failures.

Stereo acquisition dependence remains visible despite exact routing checks.
R067's worst whole-capture differing-pitch dependency is 0.058070 FS versus
B088's 0.005801 FS; S003/S007 are 0.002839 FS. All failures occur during onset
acquisition; declared steady windows meet the 1e-6 FS bound. The larger R067
transient is a regression, not a global stereo pass.

Raw silence remains byte-identical to B088 in every finalist: inherited startup
peak about 0.00615476 FS and late floor about 1.77836e-6 FS. Original silence is
zero. No baseline is subtracted, and low-level whole-run peaks can be dominated
by startup. The -120 dB tail observation is right-censored by that retained
floor. Peak/clip/envelope/tail statistics do not imply a perceptual verdict.

Two mistaken short command timeouts interrupted **functional harness preflight**
checks, with partial results preserved and scopes disclosed. Metadata-reader,
inventory and narrative-audit assumptions were corrected with original versions
retained. These are distinct from the successful one-attempt R/S, phase, fresh
capture and finalist-validation audio campaigns. The 092 checkpoint's reported
2048 claim was a prose error: all 32 B088 preflight records actually say 2417.

The [blind preparation report](../../evidence/formant-400/agent097-report.md) provides
five local opaque sessions: all three finalists and two labelled calibration
baselines. Each has the same eight predeclared natural ±3 cases and 32 balanced
trials. All 480 WAV copies preserve capture bytes; keys, identity maps and seeds
are private outside the sessions and Git. Startup, delay, level and tail cues
remain audible. There are zero listener responses and no listening verdict.

Exact plugin-specific acquisition/audit programs are retained as
[code snapshots](../../evidence/formant-400/reproduction/README.md); DSP Lab still
owns their shared transport, signals, metrics and ABX preparation.


The complete plugin unit suite passes 62 tests. Twenty F400 and six unchanged
attestation tests were also independently exercised. The unchanged skin checks
pass four tests and skip four because generated assets and an earlier Mac
fixture are absent. This round changes no skin or MPC installation.

The first Linux CI build produced the package but exposed a capture-test fixture
that reused acquisition-machine metadata paths. The fixture now creates coherent
synthetic public artifacts within its own temporary checkout. An actual relocated
copy reproduces the original failure and passes all six guard tests after the
fixture-only fix; both cross-artifact binding mutations and the named missing-source
guard remain exercised. All 62 local tests pass again. No captured DSP, comparison
code, protocol, threshold, reference or measurement changed. See the
[portability evidence](../../evidence/formant-400/ci-portability.json) and
[independent review](../../evidence/formant-400/agent100-ci-portability.md).

All 100 requested agent identities are recorded in the
[registry](../../evidence/formant-400/agents.json), with concurrency bounded to the
coordinator plus three workers. Resuming an agent does not add another agent.
Actual spawn history is coordinator-attested; the independent review verifies
100 unique registry identities and 80 linked candidate-worker report hashes.

## Build, APIs and retained evidence

Install the pinned DSP Lab environment as described in [DSP_LAB.md](DSP_LAB.md).
The [development API](FORMANT400_API.md) documents generation, explicit family
loading, the 154-case runner, controls, errors and provenance. The
[fresh capture API](FORMANT400_CAPTURE_API.md) documents the public-only plan,
complete seal, one licensed campaign, execution manifest and unchanged frozen
validator. All reusable build/host/transport/metric/archive/listening mechanisms
remain in the SDK and DSP Lab; VoxShift owns DSP, controls and experiment policy.

The exact selected source projects are retained under
[`evidence/formant-400/sources`](../../evidence/formant-400/sources). For example,
from a configured repository checkout, build S003 without an installer:

```sh
python scripts/build.py "$PWD/evidence/formant-400/sources/S003" \
  --target native --toolchain gcc --native-toolchain system \
  --define F100_EPOCH=0 --define F100_INTERPOLATION=1 \
  --define F100_SUPPORT=0 --define F100_TAPER=2 \
  --define VOXSHIFT_EXPERIMENTAL_FORMANT=2
```

These are opt-in research sources. Their identities and measured scope do not
confer release, listening or hardware acceptance. Keep commercial binaries,
audio, private source manifests and blind keys local. Full reproduction of the
archived experiment requires its exact retained local inputs and installed
normally licensed reference, rather than substituting a different recording.

Primary scalar records are [R results](../../evidence/formant-400/development-results.json),
[S results](../../evidence/formant-400/adaptive-results.json),
[selection](../../evidence/formant-400/agent087-selection.json),
[complete freeze](../../evidence/formant-400/finalists-frozen.json), and the
[unchanged qualification protocol](../../evidence/formant-400/validation-protocol.md).
