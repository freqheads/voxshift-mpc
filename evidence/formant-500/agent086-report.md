# F500 agent086 independent mechanism and retention review

The retained normal-I/O board reproduces exactly. No blocking defect was found
in the declared successful-disposal / catchable-failure preservation path in
`comparison/formant500.py` at SHA-256
`edb142b622626ad09a20e037d2fc453c0808bbda562d80fbe578e0eaed15ed00`.
This review establishes bounded evidence integrity and policy behavior. It does
not identify vendor internals, establish sonic identity, or qualify a candidate.

## Independent retained-audio checks

The separate reproducer is `/private/tmp/voxshift-f500-agent086/audit.py`;
its exact results are retained in `agent086-report.json`. It imports pinned DSP
Lab audio readers, archive validation, hashing, waveform metrics and harmonic
projections. It performs no host calls, native builds, audio renders or fitting.
No new F500 private manifest, source identity, input or output was accessed.

- Counted 36 unique pairs: 32 declared diagnostic pairs and four explicit repeats.
- Verified all input/output and manifest hashes, 48 kHz/block128, complete finite
  288000-frame stereo arrays, explicit physical controls/readback, raw timing,
  reported latency and three frozen own-source native control identities.
- Recomputed 108 input/reference/native H1..H8 projection arrays, 36 complete raw
  metric dictionaries and 36 steady-region raw dictionaries exactly.
- Recomputed all 52 contrast rows and recovery residual sequences; every compared
  input suffix is sample-byte identical over frames144000..240000.
- Confirmed 24 duplicate-reference comparisons and all 12 input/reference/native
  comparisons across the four explicit repeats with actual float32 sample bytes.
- Recomputed 36 stationarity rows, each with ten 9600-frame windows, exactly.
  Maximum reference H2/H3 departure from the first window is
  0.0000444911533772 / 0.000183460417526 rad.
- Recomputed all 108 fixed-law scores, 252 frozen old-alias predictions, and all
  local minima/boundaries in all 12 declared descriptive phase grids exactly.
- Independently reread the original 26 F400 pairs: all 52 old harmonic arrays and
  their retained output hashes agree. Read the old F400 phase-board source and
  current policy/code snapshots. No historical source or reader was changed;
  no schema correction was necessary.
- Hashed the installed reference bundle's 105 files and checked archived identity;
  no binary contents were interpreted, disassembled or otherwise inspected.

## Mechanism conclusions and limits

At Formant -3/+3, zero predicts H2 with mean absolute circular error
0.435825/0.456336 rad. The best of the eight declared nonzero ratio laws gives
0.601581/0.590539 rad. These data disfavor those uncorrected single-clock laws
under the declared `(h-1)` phase convention; they do not exclude architectures
with tracker, transition or phase-correction state.

The frozen low branches give 0.197296/0.206254 rad, better than every competing
declared old50 Hz alias (best other alias0.840879/0.837650 rad). The old20 ms grid
aliases modulo50 Hz. The new integer gaps1111/2765/4983 have gcd1, leaving an
exact48 kHz frequency alias for combined H2/H3 contrasts. This does not make a
continuous clock identifiable: the full declared grid has106 retained minima
and boundaries per reference sign; its descriptive best is432.440/432.379 Hz
with0.184648/0.192954 rad error. Those values are not vendor-clock estimates.

The late suffix retains history while H1 changes by at most0.003142 rad and
H3 approximately tracks twice H2. This constrains a candidate mechanism but
does not prove a particular internal oscillator or TD-PSOLA implementation.
Non-whole-cycle gap boundaries, dropout/voicing behavior, frequency observation,
phase correction and harmonic mixtures remain confounded. The reused125/500 Hz
conditioning probes are development evidence. This board covers Formant +/-3,
not endpoint ratio .5/2 or independent Pitch/Formant native qualification.

## Disposal and failure preservation

The actual runner completes all four studies, then calls `verify_studies` before
cleanup. That function independently reads all210 case pairs and four neutral
calibrations, checks finite lengths, native/reference settings/readback and
input/output/manifest identities, reproduces every raw/fixed metric dictionary,
and requires one consistent neutral offset across the four suites. An exact
S003/B088 control additionally compares all210 candidate sample arrays with its
declared historical counterpart. No control mismatch is tolerated or rerendered.

Successful output retains all210 scalar rows, both absolute metric views and
comparator deltas, every study JSON record including exact capture manifests,
readback/calibration hashes, source/model/manifest snapshots, frozen dependency
identities, native binary and build/compiler records. The runner's final source,
runtime, compiler and binary checks execute inside the owned audio workspace.
This is sufficient for the declared scalar/source audit trail. The audio subset
is explicitly empty: disposed audio cannot be rehashed or listened to later;
a retained digest is not a retained recording. Old archive audio remains in place.

Any catchable error inside that ownership scope moves the entire workspace to
`failed-audio-workspace`, including unknown files, before DSP Lab cleanup; the
outer runner marks failure unrankable and preserves a late summary as failed.
Nine existing F500 policy tests passed. Four additional synthetic-only checks
verified success, independent-readback failure, `KeyboardInterrupt`, and
`SystemExit`, including readback-before-final-provenance ordering and complete
failure subtree preservation. These checks use placeholders/host doubles, not
new native audio. Uncatchable process or machine failure cannot execute Python
preservation; that existing API limit remains explicit.

As a limited real-archive integration check, one existing S003 case per F100,
F200, F300 and F400 suite passed finite-array, manifest, physical readback, hash,
raw and fixed metric checks. The catalog validates90 tracked artifacts; its
retained scalar matrix counts210 rows with132 primary rows. This is expressly
not a new210-case native source-exact replay and does not replace that gate.

## Remaining gates

No primary native grid, installation, merge or promotion was performed by this
review. Root must retain successful actual compiled independent-knob, endpoint,
timing/reset/causality/support instrumentation before the scored grid, complete
the source-exact native control replay, and freeze exact development artifacts.
The protocol's finalist/public-attestation gate still precedes all new F500
private access. No conclusion here relaxes fresh qualification or permits tuning
after that access.
