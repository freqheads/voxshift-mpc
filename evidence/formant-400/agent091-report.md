# Agent 091: final native stereo functional gates

All 120 routing checks pass byte-for-byte across the exact sealed S003, S007 and
R067 binaries. The separate strict independent-channel property fails in all
12 shifted rows. This is a scoped routing pass, **not a global functional pass**.

The unchanged script SHA256 is `c3b731b12ab51c6f6426c77f409651d82f6e8a34b37312d67d1f02965a6d7219` and full finalist seal SHA256 is
`f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f`. Before actual rendering, all three binary paths/hashes, exact source
trees, clean-v2 source archive paths/hashes/four member bytes, and build-identity
paths/hashes were checked against that seal. They were checked again after the
run. Runtime hashes and sealed protocol remained unchanged.

The sole native finalist execution made 150 fresh captures and 15 rows at 48 kHz,
block 128, Formant 0/-3/+3/-12/+12. All eight controls were explicit and physical
readbacks passed. An independent audit read every complete raw float32 WAV,
checked 156,000 stereo frames and finite audio, verified all input/output/manifest/
binary hashes, and recomputed the routing and channel-dependence maxima. Inputs
match the predeclared comparator preflight exactly. No native capture errors,
rerenders or retries occurred. Exit code 2 retains strict-property failures.

At the predeclared 1e-6 FS absolute bound, swapped different-pitch/anti-phase
channels, duplicated mono, and induced idle-channel isolation all have zero
error. Every anti-phase and isolated active-channel comparison against its
separate mono capture is also byte-equal. Neutral passes strict independence.

Whole-capture maximum difference (FS) between the differing-pitch right channel
and a separate duplicate-mono render is:

| Formant | Original | B088 | S003 | S007 | R067 |
| --- | ---: | ---: | ---: | ---: | ---: |
| +0 | 0 | 0 | 0 | 0 | 0 |
| -3 | 0.0124040768 | 0.000914081931 | 0.00044734776 | 0.00044734776 | 0.0083045885 |
| +3 | 0.0178847536 | 0.00157076493 | 0.000768724945 | 0.000768724945 | 0.0141917989 |
| -12 | 0.0313082524 | 0.00242544012 | 0.00118700438 | 0.00118700438 | 0.0228863321 |
| +12 | 0.0826219851 | 0.00580139155 | 0.00283918553 | 0.00283918553 | 0.0580698622 |

All over-bound samples occur between output frames 14415 and 21648
(0.3003125–0.451 s), before the fixed 0.9–2.1 s output window; all finalist steady
windows pass with maximum <=8.49366188e-7 FS. The property failure is inherited
in kind, but R067 materially worsens its onset magnitude relative to B088: +12
is 0.0580698622 versus 0.00580139155 FS (difference +0.0522684706 FS). S003/S007
have lower measured onset dependence than B088. Full raw captures and failures
remain retained, and no onset samples are excluded from whole-capture gates.

All 15 raw silence captures are byte-equal to the known-source B088 preflight.
Inherited startup first becomes nonzero at frame 34, peaks at 0.00615476025 FS
at frame 1009, and has a final-half-second maximum 1.77859272e-6 FS. This is
reported separately from induced signal transfer; no zero raw silence or zero
raw-startup crosstalk claim is made. Raw anti-phase sums are retained as
descriptive results, consistent with the declared nonlinear/common-startup policy.

One additional pre-render inventory check initially asserted that DSP_LAB.md
must be enumerated in the finalist seal. That check stopped before any native
render. Its failure record is retained; the documentation instead matches the
original frozen preflight hash. Every target artifact already matched the seal,
and no sealed code, protocol, tolerance or runner changed.

Local complete summary: `/private/tmp/voxshift-f400-agent091/finalists-once/summary.json`

Summary SHA256: `582fffb249416812a626c1315db08dffc6856d2044be6b7bd58eae01751b18aa`

Scalar details, per-case hashes, runtime/source identities and all failed
properties are in `agent091-report.json`. The raw capture audio stays local.
No vendor/private reserved F400 material was opened; no installation or merge
occurred. These synthetic gates do not establish fidelity, listening, sonic
identity or hardware acceptance.
