# P100: every control in isolation

This is a new user-requested 100-agent round based on VoxShift main
`a6bdc5ffb18e923c7a9c212cb7f3092525f8e3b9`. The objective is intended signal
behavior and close Little AlterBoy sound, without bit-exact reference output.
The actual launch registry is `agents.json`; planned roles do not count as
launched agents. At most three workers run alongside the coordinator.

The adopted machine-readable policy is [protocol-v2.json](protocol-v2.json),
SHA-256 `95d86518bbdca850c1052a7377c7659c2483f7195097e2278c45fb65654fc956`.
It incorporates the [initial proposal](agent001-protocol-proposal.md), with one
prospective input-only amendment before any target signal capture: retain the
quiet D002 excerpt and include all four already-selected development inputs
at equal weight. Natural feature windows cover their entire fixed two-second
body. No input was replaced based on activity or target output.

The 54 tagged states cover eight sonic controls; 46 control vectors are unique.
Output has no Little AlterBoy counterpart and receives an analytic gain check.
The two meters and Preset selector get separate state/binding tests. The sonic
baseline plans 173 native and 155 reference outputs, plus four impulse-path
contexts and silence per processor: 338 outputs. Another 22 auxiliary native
outputs are a separately implemented/executed engineering budget, making 360
planned outputs overall. Planned counts are not claims of completed captures.

Use normal licensed plugin APIs, readable parameter/bundle metadata and public
documentation. Do not inspect or circumvent licensing, encryption, protected
implementation or cryptographic protections. Existing hashes attest identity;
they do not identify a vendor DSP algorithm. The reference metadata inventory
has not prepared an explicit rate/block, so its latency is not the 48 kHz
calibration. Actual captures must record their own measured/reported delays.

DSP Lab at published commit `63643e8aa908042e96864ad5cbc1815e4a34211c` owns shared
transport, archives, audio validation, signals, metrics, provenance, workspaces
and listening mechanisms. VoxShift owns its DSP, ABI/control mapping, fixture
recipes and interpretation. Native builds use the SDK Builder. Host-order
extensions must preserve existing API defaults and have behavioral tests.

Judge each control's pitch, envelope, harmonic, level, mix-law, timing and state
features separately. Preserve absolute values and explicitly labeled shape-only
or endpoint-identification diagnostics. Strongest partial and first YIN minimum
are not automatically the fundamental. Calibrate ideal-shape identifiability
before target capture. Report ambiguous/missing coverage rather than converting
it into a pass. Do not add input-independent noise to copy initialization artifacts.

All F100–F500 sources are development. Four new heldout sources span four
directory-defined groups in ONE unused collection; independent singers or
sessions are not established. Their identities/audio stay private until exact
finalists, source/build/runtime/framework and rules are frozen and independently
attested. Keep the original reports, old runtimes and old captures unchanged.

Retain all baseline, selected diagnostic, finalist, validation, listening and
failed-case artifacts. Only prospectively declared broad-development success
audio may be disposed after independent second reads, feature recomputation,
finite/readback/identity checks. Preserve compact scalars and provenance. A hash
is not retained audio. Inaccessible native buffers or raw stdout rejected inside
a shared API cannot be claimed recovered; document such limits explicitly.
Do not delete old evidence or user files. New persistent artifacts target less
than 2.5 GiB, have a 3 GiB budget, and stop before free space drops below 1 GiB.

The [domain/role allocation](agent002-candidate-families.json) reserves 80 middle
roles 005–084 and 16 final roles 085–100 after four framing roles. These are
distinct source, measurement, candidate and verification tasks, not a demand
for 80 arbitrary DSP variants. Preserve controls already behaving correctly.
An integrated candidate must run the full matrix and keep per-family results
visible. Listening preparation without listener responses cannot establish sonic
identity. No automatic installation, main merge or publication is part of this round.
