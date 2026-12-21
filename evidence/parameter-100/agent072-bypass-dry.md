Agent072 completed the actual retained Bypass audit. All eight Bypass-on logical rows meet the original ±0.1 dB body gain budget on both channels of both processors. Maximum native body gain deviation is 3.66e-9 dB. Fixed known-waveform residual peak is at most 5.97e-8 native and numerically zero reference. These are measurements, with no bit-identity or exact decimal-peak gate.

The 16 logical rows include neutral off/on on H125 and BURST, and audible off/on on H125, BURST and all four anonymous natural inputs. This reads 32 retained sonic captures plus four impulse calibrations. All used input/output/manifest/config/measurement identities are checked against the immutable 338-output baseline before reading audio. Exact readbacks and all requested states are retained. Native maximum physical error is 2.39e-6, normalized error 2.39e-8; reference numeric error is zero. Enum/boolean states match exactly.

Independently recalculated impulse delays are native 2048 and reference 2417 for the audible bypass path, matching reported latencies. The original neutral delays remain native 2048/reference 2419. The report preserves that original global comparison separately: H125 Bypass-on has reference residual RMS 0.0608129 with the two-sample neutral offset. No per-case delay, gain, polarity or DC fit is used. The bypass alignment supports a functional path test only.

Both channels retain full/body/onset/end/tail measurements, each BURST onset/offset/gap, quiet windows and contiguous 50 ms curves locally. The compact report publishes onset/body/tail for every row plus global-neutral and quiet descriptors. Bypass-on preroll, tails and declared BURST gaps contain zero output. Bypass-off rows remain context descriptors: reference neutral H125 body gain is about -2.785 dB versus native about 0 dB; audible H125 native -6.734/reference -1.853 dB. These off states are not dry-path acceptance requirements.

D002 is preserved at its original levels. Its 79,200 selected quiet-body frames have zero source samples, so a quiet nonzero gain cannot be inferred there. D003 includes 7,200 frames with nonzero RMS near 1.5e-8; the raw low-level descriptors remain visible. STEREO and natural neutral-context rows are absent from this baseline. Switching, automation, listening and independent stereo coverage remain unresolved.

Source routing makes Bypass take precedence over Output and Mix. Separately preserved evidence is the existing 25-check native functional report, whose Pitch +12, Output -12, Bypass On check passed. That older 16-bit WAV check is not pooled with this floating-point baseline or used as reference fidelity evidence. Preserve current Bypass routing; this audit makes no production change and creates no host, render or runtime changes.

Reproduce from the worktree:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent072_bypass_dry.py
```

The JSON binds exact source/data/method identities and the local detailed report by SHA256. Full precision curves and private identity records remain in `/private/tmp/voxshift-agent072-bypass-dry-full.json`.
