# C006/C007 independent history and causality audit

The reviewed source has a safe conditional 32,768-sample history budget and
an independent integer source cursor. Two defects remain: a zero-biased read
minimum diagnostic and an incomplete retained-grain capacity argument during
repeated eligibility changes. This is source review and synthetic arithmetic,
not native measurement, tracker validation, or evidence of reference fidelity.

Reproduce with the attested interpreter:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent008_check.py
```

The companion JSON records the exact source hashes, stable before/after hashes,
DSP Lab published pin `63643e8aa908042e96864ad5cbc1815e4a34211c`, six rates,
extremal stencils and both counterexamples. No source template was changed.

## Bounds independently checked

The domain is 8--192 kHz, accepted analysis frequency 65--1000 Hz, independent
P/F in [.5,2], Transpose, Link off. Every tick writes input n first and uses
`t=n-D`; neither ratio multiplies that cursor. Integer-plus-fraction stamps
retain local precision. Reads obey `q-t=-age+(F-1)*u`, with `age<=sr/65+1`.

For C006 `S=2*sr/65`; for C007 `Smax=2*sr/65+1`. Thus the source excursion
term is bounded by S, and the guarded four-point history requirement is
`ceil(D+A+S+4)+1`. The actual interpolation checks `floor(q)-1` through
`floor(q)+2` against `[n-32768+1,n]` before any ring access. Negative samples
are declared zero prehistory; overwritten nonnegative samples are rejected.

| At 192 kHz | C006 | C007 |
| --- | ---: | ---: |
| Fixed D | 8192 | 16384 |
| Maximum S | 5907.692308 | 5908.692308 |
| Maximum anchor age A | 2954.846154 | 2954.846154 |
| Conservative minimum H | 17060 | 25253 |
| Remaining ring samples | 15708 | 7515 |

At synthetic input clock 98321, the extreme checked lower stencil indices
are 81265 (C006) and 73072 (C007). Both exceed the actual oldest sample 65554.
A 16,384-sample ring would start at 81938 and fail those configurations by
673 and 8866 samples. These are conservative geometric configurations, not
captured requests from native processing.

C007 never interpolates pending grains. Its previous-grain finalization tests
the possible left edge before making support immutable. Across all rates the
conservative delay budget has at least 564.076923 samples beyond the full
future-center/support/four-guard requirement; the minimum occurs at 24 kHz.
C006's corresponding smallest margin is 566.076923 at 48 kHz. Above these
delay crossovers the delay coefficient exceeds the required support slope;
below them fixed delay gives the stated minima. The bounds therefore cover
the continuous rate interval, rather than just the six table rates.

Dry and generation reads have delay `D<32768`. The existing STFT wet output
receives another `D-2048` samples, between zero and 14336, also inside its
ring. The explicit reset at `INT64_MAX-4*History` leaves ample arithmetic
headroom for the reviewed bounded stamp offsets. No unsafe ring indexing or
ratio-dependent source-clock step was found.

## Concrete defects

**D008-1, diagnostic:** both observation structs initialize `minimumRead=0`
and interpolation updates it with `min(previous,i-1)`. A positive-only request
sequence with lower indices 104, 109, 117 reports zero although its actual
minimum is 104. This affects provenance interpretation, not source reads.
Locations: C006 lines 26/138; C007 lines 26/176.

**D008-2, bounded fallback/capacity proof:** inactive input sets `active=false`;
the next active tick seeds a new generation without clearing retained old
grains. Consider sustained voiced input and Link alternating false/true each
sample. Each even tick seeds one grain, while old generations remain retained
until the delayed source cursor passes their support. At 2048 samples after
the first voiced seed, all checked rates attempt seed 1025 with 1024 grains
still present: `D>=2048` means even the oldest grain cannot yet be pruned.
The script reproduces the exact relevant prune/add queue branches using an
eligibility fixture; it does not execute C++ or simulate Tracker acquisition.

Both templates safely count/reject the new grain, so this is not a memory
safety finding. It invalidates an unconditional <=579 retained-grain argument
across arbitrary mode/eligibility transitions and can delay grain
reacquisition. C007's isolated seed grains also remain pending because a new
generation cannot finalize them. Native transition tests must retain these
capacity/fallback counts. Locations: C006 lines 83--117/224--231; C007 lines
92--155/272--279.

## Exact primary source identities

| Own-source template | SHA-256 |
| --- | --- |
| `comparison/native_templates/Parameter100Engine.h` | `e877f88575e6a4e9a44aa47a09c377524e0bdc3184cddc876bad73b8791b4ec0` |
| `comparison/native_templates/Parameter100AdaptiveEngine.h` | `52403066d415502786eba8389b12bfda76a33713b2ac9ff553656c640accb71b` |

The JSON additionally hashes both generation adapters, the own-source legacy
engine and plugin entry, dependency pin, three supporting design notes and
this audit's script. No hosting, audio, heldout/private manifests, vendor
inspection, installation, commit, or DSP/core edit was performed.
