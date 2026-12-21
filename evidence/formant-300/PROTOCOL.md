# Third 100-agent formant investigation

User objective: isolated-formant sonic identity with Little AlterBoy. Metrics,
functional gates and listening are separate evidence; no scalar objective proves
identity. The installed MPC plugin and production default remain unchanged.

This round tests a different architecture: fractional epochs integrated from
tracked frequency, global or voiced-onset clock, independently selected output
epoch lag alpha and source/read phase delta, Hann or triangle windows. The fixed
80 declarations are D005..D084: alpha0/.25/.5/.75 × delta-.5/-.25/0/.25/.5 × two
clock origins × two tapers. Fixed B088 pre-quadratic wet coloration/startup is
retained. A separate source-exact B088 control is outside the grid. No grid model
is passed off as an unchanged incumbent. Equations and bounds are in candidates.json.

A near-neutral phase blend is an engineering regularization, not an identified
vendor law. Actual requested ±.01 semitone reads back zero; ±.1 changes phase
substantially. The new availability guard prevents crossfading toward absent
grains during acquisition; supported causal cubic samples are required. Ring
pruning iterates logical oldest-to-newest. Seeded own-engine onset tests found
1,529 unsupported blended frames before the fix and zero after it.

All F100/F200 recordings, including their previous reserved inputs, are now
DEVELOPMENT. Each grid candidate reuses TWO verified reference archives:42cases
from F100 and56from F200. Primary ranking uses all60nonzero natural cases,
equal10naturalinputs and6formants each. Candidate-minus-B088 residual RMS dBFS
and spectral magnitude RMSE dB deltas are averaged into the descriptive mixed
score; lower improves. Neutral and four diagnostic probes have zero primary
weight and remain separately reported. Publish each suite and both comparators,
raw and single-neutral-offset views, components, worst cases, counts and failures.
No per-case gain, phase, delay or polarity fit; no output normalization/trimming.

Both comparators are NEWknown-source builds. Source/project/framework/SDK archives,
source hashes, compiler/recipe and executable hashes exist before reserved access.
196development comparisons reproduce old comparator samples exactly; that check
is scoped to the declared fixtures and does not retroactively prove old build
provenance. New source-built default/B088 comparators are used for this round.

Before opening the new private manifest or rendering reserved outputs, freeze at
most3deduplicated improving non-anchor finalists: lowest natural-shifted primary,
minimum worst shifted individual component regression among primary improvers,
and an additional eligible complex-harmonic/phase finalist. Independent review
reconstructs all80 outcomes. Tie selection deterministically byID. Harmonic
projections use integer-cycle recording-time windows and explicit fixed-neutral
phase offsets, not fitted per-case corrections.

Adopt validation-protocol.md before outputs. New8inputs include6unuseddry stems
and2seeded diagnostics. They span2collections and5conservative broad groups, with
one linked pair; no6singer independence claim. Root/optimizers do not inspect
private identities/audio until the full source/binary/comparator/harness/protocol
seal. Only one reserved pass; no post-result tuning, replacements or reselection.
Both component means must improve vs BOTH newcomparators, with no natural shifted
component regression>+1dB. This is predeclared engineering assessment, not hearing
threshold/release approval. Ifnone qualifies, retain B088 research incumbent.

Shared DSP Lab supplies hosting, reference archive checks, signals, measurements,
provenance and listening infrastructure. Reuse the existing unchanged VoxShift
formant200_validation.py for the explicit56case reserved protocol; do not clone
its transport/metrics. Plugin equations, profiles, control mapping and endpoints
remain local. Exposed vendor metadata and normal licensed I/O are permitted;
protected text/DRM/decryption/unpacking/debug dumps are not. Vendor binary matches
all105archivedfiles/version5.5.4.18982, so no protected code inspection retry occurs.

Actual agent allocation:001mechanism,002model,003reservation,004adapter;
005..084onegridcandidateeach;085normalclockprobe,086publicbinarymetadata;
087harmonicselection,088independentselection;089neutral/latency,
090ABI/state/invalidcontrols,091stereo,092transitions,093rateblockresource,
094levels/tails;095freshreference/comparators,096frozenfinalists,097blindprep,
098provenance,099reproduction,100promotionassessment. All100mustactuallylaunch;
resuming an interrupted existing agent never increments the distinct count.
