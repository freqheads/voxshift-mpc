# Native rolling renderer on local vocal recordings

The natural-envelope, source-origin profile completed 72 actual native captures
across eight development recordings. All declared signal and host checks pass:
finite full-length output, zero reported queue, expected runtime settings and
controls, working meter callbacks, no flagged dropouts, zero ordinary
model/history/filter failures and settled tails.

These checks do not establish pitch or formant accuracy on natural material,
listening acceptance, physical monitoring latency or production readiness.
Independent stereo processing and dynamic pitch coverage remain separate
qualification work. The default and installed plugin have not changed.

## Inputs and execution

The frozen development cohort contains `splice-01` through `splice-06` and
`existing-vocal-0/1`. Each full clip ran all nine Pitch/Formant combinations from
−12, 0 and +12 semitones, at its native sample rate. The source levels were
preserved with no resampling, cropping, fitted gain, delay or polarity. The
canonical recordings had already been copied locally before their audio was
read. All input and output audio stayed on this Mac.

The two reserved clips, `splice-07/08`, were not decoded or rendered in this run.
Their prior R4 baseline exposure remains disclosed in the
[partition policy](ROLLING100_VOCAL_PARTITIONS.md).

The actual library used core
`39a30e2285d9ccdb1139c0a2e1738f6843b549a0cecd024c3895222e5a91f5a9`,
noneditable DSP Lab
`c9708385e89e8054c9dfe0c6010d3214826f5036`, and observer version 2.
The observer verifies the copied natural-envelope setup and stable-YIN
preference, rather than assuming the requested build profile was applied.
The root coordinator reviewed the synthetic grid and actual native checks,
then wrote a ready flag bound to the exact freeze, profile and development IDs.
This was an execution authorization, not a sonic acceptance verdict.

## Levels and remaining review

Twenty-four outputs exceed unit peak; the largest raw peak is 2.81123 FS in
`splice-03`, Pitch −12 / Formant +12. No limiter or normalization conceals these
levels. Input/output RMS, both channel peaks, adjacent-sample changes, hashes,
complete host checks and ordinary failure counters are retained per case.
The stable-YIN conflict preference is exercised in every development recording;
its override counts are diagnostics, not evidence of known true vocal pitch.

Local output WAVs are retained for diagnosis and audition, without being added
to Git. The full local report is
`/private/tmp/voxshift-rolling100-development-vocals001/summary.json`.
[Compact scalar evidence](../evidence/rolling100/development-vocals-root.json)
contains all 72 outcomes without recordings or private source filenames.

Use the [native vocal API](ROLLING100_NATIVE_VOCAL_V3.md) for a fresh prospective
run. Preserve the exact source/build and input bindings; a changed renderer
requires a new freeze and ready flag. Do not reuse this result for a newer
stereo model or treat it as reserved-cohort or listening acceptance.
