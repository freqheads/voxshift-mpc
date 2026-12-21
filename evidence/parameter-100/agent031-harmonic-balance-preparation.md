# Agent031 preparation checkpoint

Preparation is complete; actual baseline analysis awaits root authorization and
verified retained D220 record/audio paths. No native/reference outputs were
hosted or read, no vendor binary was read, and no production DSP was changed.

`comparison/parameter100_harmonic_balance.py` reuses agent030's existing
level-response and union-harmonic comparison (which itself reuses agent029).
It adds descriptive H2/H3 and truncated even/odd energy interpretation without
remeasuring the existing core magnitude, RMS, gain, compression or bands.
Optional complex H1/H2/H3 phase observations use the published DSP Lab
`harmonic_components` primitive in the declared 400 ms/88-cycle windows with
one processor-neutral measured delay. Raw amplitudes and phases remain visible;
qualified phase deltas require joint magnitude prominence. There is no new
phase, waveform or sonic-identity pass criterion.

The focused test command passed **14/14** checks. Generated mathematical
signals cover known independent harmonic phases, absolute-time phase, fixed
delay, positive gain, polarity inversion, circular wrapping, weak/zero
components, exact floor boundaries, retained unilateral energy, input/output
ownership and malformed inputs. A polynomial of the adopted generated D220
source gives maximum H2/H3 balance error **0.000092690 dB**, and maximum
relative phase error **1.84e-10 degrees**. These are mathematical calibration
results, not measured VoxShift or Little AlterBoy behavior.

Prospective policy: `agent031-harmonic-balance-plan.md`.
API: `docs/PARAMETER100_DRIVE_BALANCE_API.md`.
Reproduction: `agent031_reproduce.py`.
Machine-readable results: `agent031-harmonic-balance-preparation.json`.
Focused test output: `agent031-tests.log`.

The core Hann magnitude descriptor and new rectangular phase projection have
different window semantics. Their magnitudes must not be forced to agree on
nonstationary material. Even/odd sums exclude DC, H1, harmonics above H8 and
nonharmonic energy. The core amplitude floor contributes unequal raw floor
energy to the different-sized groups near silence; such ratios are explicitly
inconclusive. Source identity, correct native execution, reference similarity
and listening acceptance remain separate evidence requirements.
