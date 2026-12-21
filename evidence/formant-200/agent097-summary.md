# Frozen F200 validation

Completed the sealed driver once: 3 finalists × 56 cases at 48 kHz/block 128. Exit 0; no failed or repeated successful cases. Six natural and two synthetic probes retained with all seven formants.

**No finalist meets the predeclared engineering criteria. B088 remains the research incumbent.** No tuning, reselection, promotion, listening equivalence or hardware verdict.

| Finalist | Mean dR vs B088 | Mean dS vs B088 | Mixed vs B088 | Mixed vs original | Worst natural vs B088 | Worst natural vs original |
|---|---:|---:|---:|---:|---:|---:|
| C069 | -0.074781 | -0.277341 | -0.176061 | -2.708595 | 4.652352 | 5.459208 |
| C057 | -0.094445 | -0.238013 | -0.166229 | -2.698763 | 1.344631 | 3.234431 |
| C053 | -0.321014 | 0.324114 | 0.001550 | -2.530985 | 2.946716 | 2.910413 |

Values are candidate minus comparator in dB; lower improves. Primary includes only the 36 natural nonzero cases. All models exceed the +1 dB natural per-case guard against both comparators; C053 also worsens mean spectral error against B088.

Both comparator descriptive orders are C069, C057, C053; eligible orders are empty. Raw/fixed, neutral, synthetic, positive/negative, per-voice, medians, worst cases, improvement/regression counts and every row remain in fresh-validation.json. All finalist neutral fixed offsets are zero (peak 2419 frames; reported latency 2417). Raw and fixed results versus B088 coincide; original comparator fixed-offset results differ from raw and are retained.

Seal, driver, protocol, every frozen source/binary, execution manifest, private input identities and both comparator summaries verified before/after; source files unchanged.

- Main report: /private/tmp/voxshift-f200-agent097/fresh-validation.json
- Report SHA-256: b623b2ff5d0f811c63d2ca8fecac884e1ad8887a3dd51068f3ed21c73daf7885
- Supplemental comparator rankings: /private/tmp/voxshift-f200-agent097/descriptive-rankings.json
- Before/after identities: /private/tmp/voxshift-f200-agent097/hashes-before.json, /private/tmp/voxshift-f200-agent097/hashes-after.json
- Captures and per-case manifests: /private/tmp/voxshift-f200-validation/{C069,C057,C053}/
- Licensed reference reused from /private/tmp/voxshift-f200-fresh-reference; no new vendor capture in this step.
