# Host38 offline stack audit

The frozen Host38 profiler passes a requested 512 KiB service-thread stack and
faults with SIGBUS on a requested 128 KiB stack in a macOS arm64 child process.
The heap-storage fix passes both with the same C++ fixture, controller and stack
sequence. Compiler dependencies bind each supplied header. These tests call the
exact supplied `service()` body through a private-access fixture and never call
audio processing or engine prepare. macOS has no supported default pthread
attribute setter here, so this is explicitly not the normal `start()` path.
Core limits are zero; an alternate-stack handler records only the signal marker
and exits 128+signal. No raw crash dumps or audio were collected.

Full retained-wrapper ARM64 compile/link and disassembly gives a service frame
of **138,592 bytes frozen versus 5,984 bytes fixed**. The frozen result matches
the exact deployed ARM64 artifact. This comparison uses the original sixteen
consumer source files, verified SDK headers, original policy definitions and
Cortex-A55 target. Link stripping was omitted only to retain service symbol
names; neither ELF was executed or packaged. Native fixture prologues separately
show 134,208 versus 1,744 bytes.

**The actual MPC crash cause remains unconfirmed.** Its crash PC and service
thread stack bound were unavailable, and this native SIGBUS does not reproduce
the observed Linux SIGSEGV. The fixed source remains uninstalled by this audit.
No CPU, callback deadline, sound or hardware qualification is established.

`summary.json` gives identities, results and explicit limitations. `runs/`
retains the successful controls, faults, include dependencies and earlier setup
failures. `initial-audit/` preserves qualified/rollback artifact comparison and
exact ABI/machine-code excerpts. Binaries, caches and full redundant generated
disassemblies are excluded. The two large preexisting engine frame allocations
also exist in the verified rollback and were not attributed to Host38.

Repeat with the pinned DSP Lab interpreter and a new owned output directory:

```sh
python -I source/run-small-stack.py --output /private/tmp/new-frozen-stack-case --header source/frozen/VoxShiftHostProfile.h
python -I source/run-small-stack.py --output /private/tmp/new-fixed-stack-case --header source/fixed/VoxShiftHostProfile.h
```

The retained commands use this machine's C++17 SDK wrapper and interpreter.
`source/verify-full-arm64-frame.py` reconstructs the complete target source from
the separately retained preparation archive; its commands and hashes are in
`runs/small-stack-arm64-context03/`.

Cleanup removes only this agent's explicitly listed audit/case scratch after
verifying every durable copied file. See `cleanup.json` and `SHA256SUMS.json`.
