# P100 STATE boundary audit (source only)

This audit reads the C011-tracker build's recorded `framework/mpc_plugin.h` and
`project/src/VoxShift.cpp`. The prospective 082 plan binds their exact build/source
hashes. No malformed chunk, nonfinite control, invalid pointer or invalid length
was sent to a plugin. The four original STATE outputs are reserved for two valid
route pairs. These findings do not claim executed invalid-state gates.

`clamp` uses ordered comparisons (`mpc_plugin.h:69`). Direct normalized finite
values outside 0..1 and infinities clamp to endpoints; NaN survives because both
comparisons are false. `setNormalised` bounds-checks the index, then stores the
clamped normalized value and calls `parameterChanged` (519–525). Float mapping
can therefore propagate NaN. Bool mapping treats NaN as false, while choice
mapping calls `lround` on it; a portable meaningful selected program cannot be
inferred. The setter has no explicit `isfinite` validation. No nonfinite safety
claim is established by the valid-state captures.

The chunk loader rejects null data, length < 12 and bad magic before setting any
parameter (652–654). It checks bounds for the header and each parameter record.
Once parsing starts, it applies each known ID immediately. A later truncated
record returns false after earlier values may already have changed: restoration
is not transactional and has no rollback. `RestoreScope` clears the restoring
flag on return, but a rejected load does not reach the final pending-reset store.
One must not infer unchanged state from a zero return value.

Unknown IDs are ignored; missing IDs retain their previous values. Repeated IDs
are applied in order, so later valid occurrences win. Versions below 2 are parsed
as plain-only records; any version >= 2 uses the current plain+normalized layout.
There is no explicit version whitelist. A stored normalized value is used only
when it is in 0..1 and maps close to the stored plain value using the source's
relative tolerance; otherwise the plain value goes through its mapping/setter
(674–683). NaN can still propagate through a float plain fallback. With finite
normalized and infinite plain, both sides of the agreement comparison may be
infinite; it is not a general nonfinite rejection. No native probe was run.

Missing/truncated/oversized extra-state data can be ignored while the whole load
still returns true: extra parsing is optional, then `stateLoadPending_` is set
(686–689). Trailing bytes are not required to be consumed. The dispatcher casts
the signed VST chunk byte count to `size_t` without an explicit nonnegative
check (1014–1015), and cannot verify the true allocation behind an arbitrary
pointer/length pair. Do not claim robust rejection of every malformed host call.

The VoxShift extra-state reader accepts exactly 2 bytes, version byte 1 and original
program index 0..6 (`VoxShift.cpp:67–73`). Invalid extra metadata returns without
calling `setProgram`; already loaded parameters remain. During a valid restore,
the preset parameter callback is gated by `isRestoringState`, so restoring its
ID does not overwrite the loaded edits. Valid extra state saves the eight edited
normalized controls, selects the original program, then reapplies those eight
values. The `syncingPreset_` guard prevents preset/program callback recursion.
This is the source basis for the edited Deep House valid roundtrip pair.

The legacy 0.1 fixture stores only the original eight IDs and no extra state. A
fresh program 0 therefore retains program 0, meter IDs and selector identity while
receiving the eight sonic controls. Both legacy routes use those exact fixture
normalized values; requested physical readbacks use the original protocol
tolerance. No predicted multiply/add rounding bits are acceptance criteria.

The final identical lifecycle deliberately calls suspend, sets rate and block,
then resumes. Rate/block invalidate preparation; resume prepares and resets;
the first audio call consumes pending program/state reset (`mpc_plugin.h:552–588`).
Full before/after observed state and PCM are compared only after that same
lifecycle. This validates deterministic restoration from reset, not seamless
live restoration, malformed-state robustness or actual MPC/ARM behavior.
