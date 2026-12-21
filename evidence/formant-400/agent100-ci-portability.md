# Agent100 CI portability addendum

The first hosted Linux unit run failed one capture-guard test because its
synthetic fixture combined current-checkout artifact paths with absolute paths
from the real acquisition metadata. The unchanged capture adapter correctly
rejected that inconsistent protocol/schema binding. This was a test-fixture
portability defect, not a DSP or experimental-result failure.

The fix changes only `tests/test_formant400_capture.py`: its synthetic public
metadata, protocol and schema now share a temporary fixture directory. The
private fixture path intentionally does not exist. The public reservation hash
and real capture checks remain unchanged. New negative protocol/schema binding
checks refresh the outer metadata hash, so they exercise the cross-artifact
guard itself. The omitted-source test now requires its specific source/build
linkage error, avoiding a false pass on an earlier metadata mismatch.

Independent review checked the test-only diff and reran all six capture-access
tests successfully. Root also extracted signed base
`b3b03bb3a1292fb0b2ea6833047a3f32dd94ce23` into an actual relocated checkout;
both child logs confirm that the imported adapter came from that checkout.
The original fixture reproduced the same error (exit 1); replacing only the
test file made all six tests pass (exit 0). The relocated adapter bytes are
identical before and after. The subsequent local full-suite log records all
62 tests passing. These local checks are separate from the ensuing hosted CI.

| Verified artifact | SHA-256 |
| --- | --- |
| Relocation proof report | `899c44b055a96285aa014c25a2221a2f1a7e03abe853abe5b55e29385f3764b2` |
| Relocated failure log | `9e04a03aba811e4d4ab66145f63d443d93bb1abf0774246e118b15621e666289` |
| Relocated passing log | `c3188b49a88863c9b63bfd5831f0eecf0aa2dc49d3dc0c9184433e074c0c6711` |
| Corrected test fixture | `420285bc8d6ccfc2eb62545a5778c59cf80f161a2fe5f556d17788bfc794671b` |
| Unchanged capture adapter | `f1d565821287cbbc03efd8d0f70061ce8612481b60dfd9e11f347a71e960b2a0` |
| Unchanged complete experiment seal | `f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f` |

The retained proof report is `/private/tmp/voxshift-f400-ci-portability.json`;
it records the relocated path, original/corrected fixture hashes and both logs.
No DSP, capture/validation implementation, protocol, threshold, frozen binary
or recorded experiment audio changed. No fidelity metric was recomputed and no
reference/reserved capture was repeated. All failed qualification and strict
functional findings in agent100's original assessment remain unchanged.
This is a resume of the same agent100, with no additional agent count.
