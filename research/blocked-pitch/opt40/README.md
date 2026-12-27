# Opt40 recipes

This directory owns VoxShift's fixture composition and acceptance policy. DSP
Lab owns signal generation, native rendering, workspaces, hashes, paired-order
statistics and the shared FFT/cache mechanisms. See the
[API and qualification report](../../../docs/ROLLING_OPT40.md).

The frozen consumer base is `8461d98d44b6f38079de960490bcc28a0468def8`.
Historical preservation recipes intentionally bind the installed DSP Lab pin
`3ef60db5648d3bdf6fcd728e77b0e7751f8469e3` and a separately hash-verified candidate
include tree. Do not replace that environment or edit its expected identities
to follow a newer current pin.

| Recipe | Purpose and limits |
| --- | --- |
| `preserve40.py` | Separate mirror/cache/combined, complete original17+20 preservation with selected-header dependency proofs. Unpaced; not a timing result. |
| `automation40.py` | The existing actual native entry probe, six builds/eighteen runs. Records exact stdout/stderr and its explicit coverage limits. |
| `bench40.py prepare` | Binds qualified native artifacts and generates synthetic inputs outside measurement. Creates a fresh immutable plan. |
| `bench40.py run` | Requires that plan, unchanged files/interpreter/package and an explicit root START token. Serial native captures only, hard 180-second bound, no retries or device API. |
| `device40_prepare.py` | Offline Cortex-A55 SDK cross-build and source/header/ELF/dependency freeze. Does not execute the probe or contact the device. |
| `device40_readiness.py` | Before execution, binds an explicitly reviewed coordination-policy amendment. Keeps the original controller and a proved one-predicate derivative; does not change DSP, metrics or thresholds. |
| `device40_policy_check.py` | Offline controls for release validation, failure evidence, bounded publication and readiness modes; no DSP or device execution. |
| `device40.py check/run/evaluate` | Thin policy over the retained SDK controller: source-bound, single-use, synthetic standalone ARM screening, with complete own/cross-role output/control/FP checks and exact-owned cleanup. Requires the separately bound root release for `run`. |
| `NEXT_ANALYSIS_PREPASS.md` | Unimplemented locality proposal; no timing or quality result. |
| `ANALYSIS_PREPASS_ASSESSMENT.md` | Source-bound dependency assessment and minimal-row proposal; not an implemented optimization. |

Use `--help` for required explicit paths. The maintained preservation recipe is
frozen at SHA256 `ce94b7400727af844529229a38b05a043b4ba8fe8204cc79a79a9a732dd1bcf2`;
the native benchmark recipe is frozen at
`58805025b8542f749de4bd1d44b66422e0eee72896a337a9ffde0841b1a09bca`.
Completed records retain the exact recipe actually used, including earlier
versions and setup failures. Replaying frozen recipes after new source commits
requires their bound source snapshot, not altered historical expectations.

Evidence lives in [`evidence/blocked-pitch/opt40`](../../../evidence/blocked-pitch/opt40).
Source/scalar archives preserve original relative paths and member hashes;
they contain no audio. Generated output is disposable and removed after its
exact checks. The cache/combined native artifacts and prepared inputs are
temporarily retained only while the already prepared native benchmark depends
on them. Keep their receipt paths unchanged until that benchmark runs or is
explicitly retired.

No recipe here authorizes plugin installation, an app restart, transport
operation or a production default change. Actual device measurements require
a separately bound plan and coordinated device window. Preserve every miss
and failure; zero native misses is not MPC acceptance.

The standalone device screen has its own prospective plan in
[`device-screen01`](../../../evidence/blocked-pitch/opt40/device-screen01),
separate from the unchanged native plan. It declares twelve cells and
twenty-four captures: baseline/cache/combined across the same four synthetic
cases, each unpaced and paced, with all 10,347 paced callbacks counted. Its
device window is at most 300 seconds, including exact-owned process/file
cleanup. There is one paced observation per role/case; unequal CPU exposure
prevents a causal speedup claim. It is not the full historical workload or the
installed application's audio scheduler.

The normal coordination mode requires three actual owner ACKs. The separately
recorded fallback retains two actual ACKs and explicitly records the UI
thread's three empty completed replies and idle/no-tool metadata as a
**non-ACK**, together with the root's bounded standalone-readiness decision.
It selects only the one-predicate derived controller; it never sets the
all-owner-ACK field to true. This is a coordination-policy decision before
device execution, not a changed output or deadline gate. Every contacted owner
still receives START/END, and no plugin/app/transport changes are part of the
test. Readiness, source identities, expiry and successful cleanup remain
required in both modes.
