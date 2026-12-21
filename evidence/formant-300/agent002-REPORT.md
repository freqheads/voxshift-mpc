# Agent 002 model architecture

Implemented only `comparison/formant300_models.py`, plus scalar declarations/checks and this evidence. Root and mechanism agent001 reviewed the architecture before the review-ready generator. No new private F300 inputs, reference capture, vendor code, installed plugin, default engine, or frozen model was accessed/modified by this task.

The 80 D005..D084 declarations are the Cartesian product of alpha=0/.25/.5/.75, delta=-.5/-.25/0/.25/.5, global/onset integrated fractional epochs, and Hann/triangle tapers. Output grain half-support remains T/r; gain remains sqrt(r). Source reads are q=m+r(t-m)+delta*g(F)*T_m, with g(F)=min(1,abs(smoothed formant_)/1 semitone). The B088 pre-quadratic wet filter and generative startup recurrence remain fixed. This changes clock/epoch architecture rather than repeating the failed F200 local width/gain sweep.

Alpha is implemented by initializing the integrated phase to -alpha. Frequency increments occur for each interval ending at sample k; fractional crossing interpolation emits m=k-p*T_m before wrapping p by one cycle. Global clocks run through unvoiced gaps. Onset clocks restart at voiced onset and skip that tick's increment; alpha=0 emits an onset mark. Reset clears history, marks, wet/startup state and phase/voicing. Stale marks are pruned even during unvoiced intervals.

For every stored mark, T_m<=sr/65. With t=clock-N and d=t-m, support |d|<T_m/r, the exact excursion is q-t=(r-1)d+delta*g*T_m. Thus E=(abs(r-1)/r+abs(delta))*sr/65 bounds both signs and both edges. Activation requires max(sr/(65*r),E)+3<N and N+E+3<History. The first bound covers newest required mark/window extent and newest source stencil; the second covers oldest overwritten-history risk. Actual four-point interpolation additionally rejects every unavailable/overwritten stencil. At qualified 48 kHz, max E=1107.692308 and max half-support=1476.923077 samples. Marks increases from64 to128 in candidate sources only; fastest possible tracker period is46 samples, so128 marks span at least5888 samples, exceeding N+max support=3524.923077. Tracker voiced-state changes occur at1024-sample analysis updates, so onset reinitialization does not introduce arbitrarily dense marks.

B088 is preserved separately as `B088-control`, with all source bytes checked against frozen F100 hashes and its original definitions retained. No member of this new grid is an exact incumbent anchor. Source/control preservation does not claim a binary has been built or audio identity tested here. Installed MPC and production defaults remain unchanged.

Identifiability remains conditional: symmetric-window M/P phase constrains alpha+delta modulo half cycles; it does not independently identify physical epoch/read origins. Agent001's new unseen-phase diagnostics support approximate clock-conditioned linear behavior, with weak mirrored terms and remaining state dependence; they do not uniquely establish these model internals. Near-zero ramping is an engineering regularization approved by root, not an identified vendor law. Normal-I/O evidence from agent001 shows requested ±.01 quantizes to0, while actual ±.1 has substantial H1 phase offsets; continuity is unproven. The ramp leaves every shifted development setting ±3/±6/±12 unchanged. Irregular dynamic epochs and exact-zero grain bypass still need transition validation.

Verification: all80 declarations unique and source hashes checked;20,160 scalar source/window/stencil-bound checks pass; fractional steady clock origins checked for all alpha; near-neutral ramp/shifted-setting invariance checked; separate B088 source hashes pass. All80 generated native headers pass clang++ C++17 syntax checks. Initial syntax invocation lacked the SDK C++ include directory; rerun with explicit installed SDK include/root succeeded for all80. No audio or reference-fidelity claim follows.

Review artifacts: `/private/tmp/voxshift-f300-model-review-002-v3/candidates.json`; retained declarations `agent002-model-declarations.json`; scalar checker `agent002_scalar_checks.py`; current scalar report `agent002-scalar-checks.json`. Earlier draft/v2 scalar reports are preserved rather than overwritten.

Generator SHA256: `801f3abff16e692eca1c7fb21c878bbb924bdf39431119ae7a02ec284a76ec0f`.


## Acquisition availability correction (supersedes the first review draft)

Root identified a real availability hole: markCount>=3 and current voiced state can precede any supported mark at delayed output time t=clock−2048. A deterministic own-engine D005 native probe confirmed1,529 frames of unsupported nonzero grain mix in the previous draft, first frame14776 and first supported frame16305. The fixture is48kHz,12000 initial zero frames followed by250Hz sine amplitude0.1 plus xorshift32(seed1234567) noise amplitude0.0001, through24000 frames total; formant+6, no vendor/private audio. Temporary test headers expose Engine fields solely for observation; DSP statements remain unchanged.

The final generator adds grainAvailable(ch,r): at least one mark must have strict window support abs(r*(t−m)/T_m)<1 and a complete valid cubic source stencil. Both activation and application require availability. This prevents fading STFT toward an empty grain sum both at acquisition and after later support loss. There is no amplitude, weight, gain, or audibility threshold in this predicate. The same native fixture now has0 unsupported nonzero-mix frames, with first supported frame unchanged16305. This is an availability correction, not a claim of full support coverage or reference onset equivalence.

Pruning also requires logical circular-ring traversal. Both grain sampling and availability now enumerate (insertion+Marks−count+j)%Marks; otherwise reducing live count after stale pruning could inspect the wrong physical slots. Scalar checks cover insertion wrap/count cases, unsupported acquisition, supported output, and all prior bounds. Exact B088 remains untouched.

Final manifest: `/private/tmp/voxshift-f300-model-review-002-v5/candidates.json`.
Final generator SHA256: `ade0bbc1e836abd314a963acccefb90b6e989dbe57f0e29c0f3fcc382317c348`.
Final declarations: `agent002-model-declarations-availability-v5.json`.
Final scalar report: `agent002-scalar-checks-availability-v5.json`.
Native before/after scalars: `agent002-native-onset-check.json`.
Earlier artifacts/hashes remain historical drafts, not frozen current source.
