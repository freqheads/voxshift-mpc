# Metadata reader correction before any final case

The frozen F400 SDK Builder records omit a `source_sha256` member. The first
agent090 reader expected the older comparator record layout and would have
raised a metadata KeyError before executing native cases. The coordinator
identified this mismatch before finalist execution. No final native attempt,
capture, failure replacement or threshold change occurred.

Preserved original `audit-pre-final-metadata-v1.py` SHA-256:
`3abd351e2ce0ed83a9c66714f446ce150ea82b0608dade3dd53ddb096dea0076`.
Original and preserved plan SHA-256:
`e673b09869ea2c68993a9bd62d9cc694e5b62a0ee6e3f3825aec84b873d6f1e5`.
The original comparator preflight and all its failures remain intact.

The correction reads F400's project from `build_argv`, requires its complete
sealed `plugin.json` plus `src` inventory to equal the actual inventory, and
checks exact definitions, build arguments, binary and recorded compiler
path/hash/version/command against the public frozen seal. Older comparators
keep their original build-record source maps and sealed plugin manifest;
their compiler command links to the supplemental sealed compiler attestation.
The reader checks that the ABI manifest entries exactly equal the public seal.
Only own build, compiler and SDK identity files are opened; private input and
vendor paths carried as public metadata are never dereferenced.

All stimulus generation, native ABI calls, state/control cases, output
measurements, thresholds and failure decisions remain byte/AST unchanged.
The final aggregate runs the declared80 cases for each of three exact
finalists and both comparator reference checks, once each. It uses a new
`finalists-once` directory; original comparator preflight remains separately
labelled. Strict NaN and malformed-state failures remain failures and lead to
the predeclared exit2. The final test does not provide fidelity or deployment
approval.
