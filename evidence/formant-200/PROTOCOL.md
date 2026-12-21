# Second 100-agent isolated-formant investigation

Objective: reduce the shifted-formant reference-fidelity gap against normal
licensed Little AlterBoy audio I/O. Functional safety, listening acceptance and
MPC qualification remain separate claims. No sonic-equivalence threshold exists.
The installed MPC plugin and released DSP default remain unchanged.

All prior-round audio is development data, including its old validation set.
This round reserves new inputs separately before optimizer work. Optimization
agents cannot access the new private inputs or outputs.

The predeclared local search has 84 variants: seven grain phase factors
0/.25/.5/.75/1/1.25/1.5, three half-support factors .75/1/1.25, two overlap gain
exponents 0/.5, and pre/post placement of the fixed quadratic wet-color model.
Triangle taper, cubic interpolation and integer peak epochs are inherited from
A022. Source sample location is m+r*(t-m)+phase*(r-1)*T; half-support is scale*T/r;
grain sum gain is r^exponent. The causal guard covers both changed support and
source excursion. Exact previous B088/B086 configurations are anchor controls.
This local parameter search is not an exhaustive architecture investigation.

Development measurements use all 42 archived prior-validation pairs, six inputs
at seven formants, 48000 Hz / block128, fixed physical isolated controls and
verified readbacks, fresh native instance/process, unchanged preroll/tail and
input levels. No new development reference captures, output normalization,
per-case gain, delay or polarity fit. Raw metrics and one neutral impulse fixed
offset per candidate are retained.

Primary ranking is the equally weighted mean of the six nonzero formants and
four natural probes of 0.5*(residual RMS dBFS delta + spectral magnitude RMSE dB
delta), relative to previous B088. Report the released original comparator too.
Diagnostics, all/nonzero class-balanced means, neutral means, worst individual
residual/spectral deltas, finite status, source and binary identities are retained.
Neutral gains cannot hide shifted failures; a mixed dB score is not a perceptual
distance. Failed or unchanged candidates remain outcomes.

Freeze at most three deduplicated finalists before any new validation output:
primary natural-shifted mean, minimum worst shifted individual metric regression,
and an additional harmonic/phase model with improving natural-shifted mean.
Independent selection review will resolve exact ties deterministically by ID.
Validation is one new reserved-input pass at the same controls/rate/block; no
post-result tuning or reselection. Both prior B088 and released original are
explicit comparators. Keep class means, raw and calibrated metrics, and shifted
results separate. Blind sessions require actual listener trials; preparation
alone supplies no listening verdict. Research-only publication is the default
unless exact-finalist functional, listening and target-hardware evidence warrants
promotion.

Agent allocation:001generator/coordination,002reserved data/protocol,
003evaluation adapter,004..087one variant each,088..094functional/mechanism
reviews,095selection audit,096fresh references/comparators,097frozen validation,
098blind preparation,099provenance,100independent promotion assessment.
All100are new distinct agent launches, with at most4active including root.
Reusable infrastructure comes from DSP Lab; plugin models, profiles, ranking and
acceptance policy remain local. Do not extract protected code, inspect licensing,
or decrypt/unpack vendor binaries. Audio and vendor binaries stay outside Git.

Reserved-data protocol adoption: `validation-protocol.md` is adopted before any
new reserved output. Its +1.0 dB per-natural-shifted-case regression bound and
requirement that BOTH primary component means improve against BOTH comparators
are predeclared engineering assessment criteria, not perceptual thresholds or
automatic release approval. Six reserved natural inputs and two diagnostics are
sealed; identities remain private until at most three source/binary finalists
and comparator hashes are frozen. Non-anchor models improving the primary
mixed development objective are eligible for development finalist selection;
if no new model improves, retain the incumbent and report that outcome.
