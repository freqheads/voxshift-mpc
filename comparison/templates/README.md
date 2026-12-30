These distinct source snapshots preserve historical wrapper contracts:

- `VoxShift-pre-live-switch.cpp` is the thirteen-parameter wrapper before the
  saved Live control. SHA-256:
  `af2f2e8532998957e83175b517bc284248302623021a10c615c112904e3ea779`.
- `VoxShift.pre-live-switch.cpp` is the fourteen-parameter, mono-aware wrapper
  before Live selected separate Studio/rolling engines. SHA-256:
  `a81fe4131b93f1e570716a04b01b122efbd1e913a63bf28eb67c313db1c76ae9`.

Research generators verify the current revision and required snapshot before
projecting their published parameter/state contracts and exact source hashes.
Neither snapshot is the production processor. Production uses
`plugins/VoxShift/src/VoxShift.cpp`; its current Live semantics are documented
in the maintained API guides.
