# Diagnostic lifecycle qualification

This round hardens the opt-in native callback observer after the Host38 loading
incident. The MPC remains on the verified previous package. Studio remains the
ordinary default; no DSP algorithm, queue, scheduling policy or dependency pin
changes here.

The existing control-role admission now precedes every explicit `worker_`
access. A readiness expiry records a failure event and a separate timeout
event, including when setup later succeeds. Failed-start joining is caught;
joining still preserves worker ownership and can outlast the two-second
readiness wait. Native selector 18 and metadata expose timeout events. See
[the diagnostic API and ownership contract](../../../docs/ROLLING_HOST38.md#read-only-native-diagnostic-status).

## Evidence and limits

- [Controlled observations](../../../evidence/blocked-pitch/lifecycle39/controlled01/README.md)
  retain frozen and revised sources with eight cases each: serial lifecycle,
  active-scope stop, overlapping controls, readiness timeout, unsupported
  active-scope destruction, timeout followed by setup exception, and a
  thread-construction allocation failure with successful recovery. The
  unsupported destruction case still terminates with expected exit 86; it is
  an observed failed host contract, not a safety pass.
- [Final validation](../../../evidence/blocked-pitch/lifecycle39/validation02/result.json)
  passes all 14 tests, including exact complete PCM/control/FP checks and the
  controlled fixture. Four actual native libraries cover Studio/rolling with
  profiling off/on. Each executes 32 load/close cycles through existing SDK
  loader helpers, totaling 128 cycles and 128 final profile-session records.
  Final records require zero service/start/timeout/collision/report errors.
- The same receipt records native, ARM32 and ARM64 SDK compilation with the
  established 28 rolling definitions. It does not establish ARM execution,
  the historical full seventeen-case preservation cohort, actual MPC loading,
  listening, or deadline admission. The original MPC crash cause remains
  undetermined. The revised diagnostic is not installed or packaged here.

`dlclose` is requested after every completed cycle. Cleared SDK handles do not
prove OS mapping removal, absence of leaks, or arbitrary concurrent close
safety. Lifecycle overlaps use controlled child fixtures; they do not prove
that MPC exercised those sequences. Existing DSP Lab `Session` handles caught
reporting failures. A hypothetical unexpected service exit still needs an
explicit borrower-retirement design before it can be called safe; no such
failure was established in this round.

The first twelve-test run remains in `validation01`, with its exact used recipe
and subsequent optimization-guard check. Final validation adds whole-run
inherited core suppression, current-case failure retention, service-error
assertions and the two additional test modules. All original cases remain.
These are correctness runs, not CPU comparisons.

## Repeat offline

Use the non-editable DSP Lab pin declared by both requirements files. The
qualification driver rejects Python optimization before creating output and
sets the inherited core-dump soft limit to zero before subprocesses. Private
vocal recordings are not used.

```sh
python -B research/blocked-pitch/lifecycle39/verify39.py \
  --output /private/tmp/voxshift-lifecycle39-new \
  --compiler /usr/bin/c++ \
  --zig-python /absolute/path/to/zig-venv/bin/python
```

The Zig interpreter path must remain lexical; resolving its venv symlink can
select an interpreter without Zig. Run on macOS using a C++17 compiler and the
matching installed headers. Output must be a new caller-owned directory.
The driver saves the exact used recipe, source/binary identities, partial loader
case outcomes, test/build logs and scalar results. DSP Lab workspaces remove
disposable SDK copies, compiler caches, binaries and generated reports on both
success and failure. No plugin installer or device action is performed.

The source-bound controlled test accepts only the documented baseline and
candidate header hashes. To repeat its baseline comparison, set
`VOXSHIFT_HOST_PROFILE_LIFECYCLE_HEADER` explicitly to the retained baseline
header before running `test_host_profile_lifecycle.py`; never silently update
the recorded hashes or expected failure outcomes.
