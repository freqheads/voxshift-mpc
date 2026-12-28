This source freezes the wrapper before the saved Live switch was introduced.
Research generators use it to preserve their published parameter/state contracts
and exact source hashes. Production uses `plugins/VoxShift/src/VoxShift.cpp`.
The generator verifies both the current revision and this freeze before use.
