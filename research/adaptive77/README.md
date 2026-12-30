# Bounded nested verification candidate

Read the [prospective hypothesis](HYPOTHESIS.md) and [API contract](API.md). This is a source-only,
default-off follow-up to tracker75, prepared before tracker76 results.
No77 compile, capture, output-quality, sound or performance result is claimed.

`source77.py` derives the source and baseline-relative patch from the sealed75
header. Generation performs no DSP:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive77/source77.py
```

`VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK=1` requires the original71,74 and75
policies. Omitted/0 adds no class fields or behavior. Preparation checks the63
references are distinct without expanding their endpoints. Each failed75
residual can trigger only one additional shared comparison; there is no new
period search or retained-decision hysteresis.

The additional observation and diagnostic getters borrow tracker-owned state.
Serialize reads with prepare/reset/tick and detach any report before its owner
is destroyed. Preparation can allocate through existing history and sinc setup;
tick and these getters allocate and synchronize nothing. Reset clears the extra
observation/counters while retaining prepared geometry. The observation belongs
to the last full-range publication; it is cleared at each new publication.

All history is filtered **analysis** audio. Audible bandwidth, rendering,
parameter IDs, Live and the output timeline are unchanged by this isolated
tracker source. Shipping Studio and rolling wrappers do not include it.
