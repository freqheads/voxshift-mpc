# SDK34 source revision1

Retained unchanged before the reviewer-requested receipt guard correction.
Original freeze SHA256:
`ba51477d2299c7004185b624ad658bebd384f47e2c35a79246c9a2b295fca199`.
Original build_witness34.py SHA256:
`5129c5bdf50344f846a938d0742f823eed34cf43f3e012c8487bbd155d6698c2`.

The original freeze's paths are relative to the SDK34 preparation root. Its
source14, algorithm/header, composition, policy and fixture remain unchanged in
revision2. This archive retains the old recipes, fixture, plan, binding templates
and freeze. Revision1 was never imported, compiled or executed by this worker.

The reviewer found that a successful compiler exit could reach built status
without requiring binary and dependency-file evidence. Revision2 requires both
files after successful exit, then always hashes the binary and validates the
dependency closure. No other finding or scope change was requested.
