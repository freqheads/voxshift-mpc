# Reference76: Studio Live continuity baseline

This research compares the current Studio build with the installed, licensed
Little AlterBoy VST3 5.5.4.18982. It characterizes vocal continuity and spectral
differences. There is no established sonic-equivalence threshold or automatic
"pulse-free" verdict. The recordings provide no pitch or formant ground truth.

The user-facing Live switch selects Studio's latency policy. Live off uses the
fixed 2,048-sample timeline. Live on allows the genuinely neutral Transpose
direct route; shifted states retain the original delayed route. The separately
selected rolling renderer is outside this cohort.

## Frozen cohort

Two complete, already copied local vocal originals are processed at their
native 44.1 kHz, preserving both channels and level. Each receives exactly one
second of trailing zeros, with no crop, resampling, normalization, new preroll
or warmup exclusion. Hosts request 128-frame blocks; the exact final short
callback is declared rather than adding hidden framing zeros.

| Condition | Pitch | Formant | Drive | Mix |
| --- | ---: | ---: | ---: | ---: |
| Neutral | 0 | 0 | 0 | 100 |
| Pitch down | −12 | 0 | 0 | 100 |
| Formant down | 0 | −12 | 0 | 100 |
| Deep House controls, Output 0 | −12 | −3 | 15 | 55 |

All conditions use Output 0, Link off, Transpose and Bypass off. The final
condition resets the factory preset's −3 dB Output to 0 dB for the common
physical-control comparison; it is not the exact factory preset. The reference
has no invented output-trim or Live control. Reference Drive is VoxShift's
percent divided by ten. Reference numeric physical readbacks allow `1e-6`
absolute error; booleans and mode strings must match exactly. Native normalized
readbacks allow `1e-6`; their Float32 physical-unit conversion allows `4e-6`
(for example Mix 55 can read 55.0000012).

Each condition has one reference, Studio Live off and Studio Live on capture:
**24 captures**, serially, each with a fresh process and plugin instance. No
synthetic calibration is included. No reference binary analysis, license
changes, device installation, MPC action or network audio transfer is involved.

## Existing APIs and ownership

`reference76.py` owns only the named fixtures, controls, lifecycle policy and
study composition. DSP Lab supplies the SDK build entry, process transport,
temporary workspaces, licensed plugin hosting, WAV input, provenance and metrics.
The existing `comparison/candidate_host.py` implements VoxShift's own native ABI.
Its additive observations record accepted Live/policy immediately after
controls/mains-on/startProcess and after rendering. Older ABI-1 libraries may
lack Live; this study requires the current fourteen-parameter layout.

The fresh `.sdk-tools/reference76-env` uses the full production DSP Lab pin
`a78841f89c93baeea496ae19b5ce8a5354c995ee`, with analysis, host and image extras.
Archived environments remain unchanged. The Studio build uses the maintained
shared SDK builder, ordinary `-O2` arithmetic and explicit Studio definitions in
an owned disposable project and SDK copy. Preparation never compiles, decodes a
recording or loads a plugin. It records ordinary compiler `--version` and
`xcrun` metadata, selected compiler/SDK marker hashes and the SDK libc++ header
policy; the actual native compile command must match that frozen selection.

## Measurements and interpretation

`metrics76.py` composes existing shared APIs; it adds no signal-processing or
generic metric implementation. It retains complete/body/tail measurements and
10/50 ms per-channel level/peak trajectories, including partial windows and
silence. Sample residuals remain available but are phase-sensitive. Even RMS
has finite-window phase dependence, particularly at 10 ms on low notes.
STFT band summaries help distinguish broadband changes from spectral
redistribution. Natural articulation, formant changes, drive and mixed dry/wet
paths can legitimately change amplitude.

Raw output chronology and levels are primary. A separate diagnostic view drops
only each plugin's reported-delay prefix, with exact changed supports and tail
truncation. It performs no delay search, gain fit, polarity fit or normalization.
Reported latency may differ from residual delay in returned audio. Final
50 ms endpoint activity at or above `1e-6` is flagged as possibly truncated;
one finite second of tail is not proof of complete decay.

Shifted Live off/on captures are expected to provide an equality control.
Neutral timelines intentionally differ. Equality failure is retained as a
finding; protocol errors stop new launches. No CPU, callback-deadline, hardware,
rolling-promotion or listening-acceptance claim follows from this baseline.

## Commands and retained evidence

Run source/parameter checks first:

```sh
.sdk-tools/reference76-env/bin/python -I -B research/reference76/test_reference76.py -v
.sdk-tools/reference76-env/bin/python -I -B research/reference76/reference76.py prepare \
  --output evidence/reference76/plan01
```

Independently review the source and exact emitted plan hash before `execute`.
Supply that full hash with `--plan-sha256`; existing output directories are
rejected. The run retains settings/readbacks, source/header/environment/input
and binary identities, manifests, scalar metrics, failures and cleanup status.
Original recordings and the dedicated environment remain local. Generated
audio, disposable binaries and build scratch are removed through the shared
workspace on success or failure; the source-first plan remains reproducible.
