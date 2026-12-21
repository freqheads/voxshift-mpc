# Agent045: reusable Quantize boundary and dynamic captures

The current C011-tracker build completed **26 retained outputs** through the
unchanged normal licensed interfaces: eight native/reference sonic pairs and
ten explicit fresh impulse/silence observations. No auxiliary outputs,
unavailable states, source edits, installs, held-out access or promotion.

Two attempts are explicit. Attempt001 could not access the installed licensing
service and completed zero outputs. Its entire failure remains preserved. Root
authorized fresh attempt002 with ordinary installed-service access; it completed
all26. No successful case was repeated and no licensing/configuration/protection
changes were made.

The single sonic state is Mode1/Pitch0 and otherwise original defaults. The
dataset contains QBOUND, QVIB, QGLIDE, the unchanged original BURST, and all four
existing development bodies, including quiet D002. Existing core make_plan,
capture_baseline, fixture generation, input levels, runtime and build are unchanged.
The original v2 protocol remains immutable. No new host or fixture mechanism.

QBOUND uses the prospective twelve 200ms late-plateau windows in both raw and
one-neutral-delay views. Independent source/native/reference families resolve
all twelve windows in each relevant view. Actual QBOUND control readbacks match
the requested state within original tolerances. Native measured/reported delay
is2048/2048 samples; reference is2419/2417 samples.

| Fixed neutral-time observation | Native | Reference |
| --- | ---: | ---: |
| Resolved late plateaus | 12/12 | 12/12 |
| Within20cents of nominal nearest note | 12/12 | 10/12 |
| Maximum nominal-target absolute error | 0.4022cents | 97.1421cents |

For both MIDI57.49 plateaus, native resolves near MIDI56.997, while reference
resolves near MIDI57.971. Reference otherwise remains within2.352cents of the
nominal nearest note. The independent input estimates remain on the nominal
side. A one-cent boundary margin and the unobserved internal tracker decision
prevent treating this discrepancy alone as a quantization-law defect. This is
bounded static evidence; no hysteresis, vibrato, glide, gap, natural-contour,
listening or sonic-equivalence verdict is made here.

QVIB/QGLIDE each retain the predeclared96 windows of4096frames with960-frame
hop, starting at12000 through103200. QVIB uses j×5ms for j0..399; QGLIDE includes
both MIDI55 and60 with55+5j/399. Later roles046–050 reuse the captured dataset.

Public scalar export: `agent045-quantize-boundary-scalars.json`, SHA
`d3b9e6985c05c94f3cb955fd6bd52e3001de92cb7a7203e99c523cd34ab06075`.
Use this export for publication; detailed window observations remain available
and full family grids remain private. The selected protocol/scripts/preparation/
scalar/failure/report package fits the100KB publishing target without including
the redundant detailed-window JSON.

Public protocol SHA:
`71ba32331f7380539035ae2546ef924f0363f8f839c09f3f0bf9a89cfd15c916`.
Private execution-plan SHA:
`7e7d9b0b45b50ba17e04c52ae5a2f3911faf140ae6adf8a42d73ff90fac8b0dd`.
Successful capture-report SHA:
`22a61914087b05dd5cb607eb69e16b2b4d7600904a71acc89a6062d56e451af2`.
Full observations SHA:
`a1c4ae9696ca8b8785adaad06056f49bee620f5e413f5871c5ee87a0f11ae7f2`.
Private full family-diagnostics SHA:
`256d4e8b5a446a580c59804bb0866b39dd8613905a5a0ec9ce312fe576742b82`.

`agent045_prepare.py` records the prospective input/method schedule and composes
the existing planner. `agent045_analyze.py` checks the exact successful report,
all referenced capture/input records, fresh independent impulse reads and peak/
delay recomputation, fresh QBOUND core-feature recomputation, and intended-
witness invariance of target-independent family interpretation. It performs
zero plugin loads or renders. Both scripts preserve pre-existing outputs.
