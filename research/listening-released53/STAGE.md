# Concrete Released53 audition adapter: source prepared, not executed

`stage53.py` and `STAGE_PLAN.json` implement the narrow acquisition/page recipe
in `PLAN.md`. The earlier pending result hashes are now bound to completed
Released53 result `97df55af...`; the source plan lists all four full PCM hashes.
This is a diagnostic audition proposal. Some later peaks and local rises remain;
the experiment is not a solved-artifact, latency, CPU or production claim.

The stage phase builds only SDK-oldglobal and Released53-on TRACE0 with the
existing runner's frozen flags, header overlays and dependency inventories.
It renders both complete clips in both roles, requiring exact full Float32 PCM
**and the complete recorded TRACE0 metadata dictionary** against the completed
result. It then calls published DSP Lab `prepare_ab` with seed 480406, retaining
only four unchanged WAVs, shared HTML/manifest and the outside 0600 key under
the fresh 0700 `measurements/listening/released53-01/` root. It never reads an
answer key. On stage failure, its new root is removed; producer scratch is
owned by `audio_workspace` and cleanup is verified on failure too.

The separate browser phase uses DSP Lab `browser_check` and the existing eight
qualified muted checks. `checks53.mjs` differs from the retained original suite
only by page50's exact duration assertion. It is a consumer assertion suite,
not another browser or player. Browser failure logs are retained before scratch
cleanup, and a staged page remains labelled pending until checks pass. Both
phases snapshot the old reference48 public session and verify it is unchanged;
its private key is neither opened nor hashed.

After root and independent source review, use the full reviewed plan hash:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/listening-released53/stage53.py stage --reviewed-plan-sha REVIEWED_SHA --receipt /ABS/REPO/evidence/blocked-pitch/dropout42/released53-listening-stage01.json
.sdk-tools/continuity50-env/bin/python -I -B research/listening-released53/stage53.py browser --reviewed-plan-sha REVIEWED_SHA --stage-receipt /ABS/REPO/evidence/blocked-pitch/dropout42/released53-listening-stage01.json --receipt /ABS/REPO/evidence/blocked-pitch/dropout42/released53-listening-browser01.json
```

The coordinator enforces the declared 240-second outer staging limit; each
compile/render subprocess is bounded at 30 seconds, the muted browser at 60.
No retries, additional controls, fitted levels, timing corrections, crops or
extra fixtures are permitted. Automated checks stay muted; human listening
acceptance is recorded separately after a working persistent link is supplied.
Do not delete either active audition as ordinary temporary scratch.
