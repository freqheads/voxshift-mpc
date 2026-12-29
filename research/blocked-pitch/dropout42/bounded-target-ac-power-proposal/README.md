# Optional bounded target-carrier power proposal

This directory contains source preparation, an additive API draft and a future
validation plan. It is not integrated, compiled, rendered or enabled by any
maintained plugin build. Both cases in the current target-level listening
session still pulse. This policy is therefore not a sufficient repair for the
reported sound.

The isolated engine overlay removes the obsolete discontinuous policy and
numbered target-power API names from the guarded prototype. Only
`preserveExisting` and `boundedCarrierStereo` remain. The latter retains the
prototype's continuous amplitude cap and explicit `capLimited` status.
Arithmetic, coefficient/DC treatment, source construction and phase behavior
are intentionally unchanged; preservation still needs to be measured.

`RealtimeSettings` defaults to `preserveExisting`. There is no renderer-factory
change, automatic enablement, new parameter/state ID or user quality menu.
Studio remains the ordinary default. Existing guided and unqualified rolling
compositions retain their setup behavior. The maintained default-off heap
preparation delta is copied exactly, including its existing scope guards.

Files:

- [Source overlay](overlay/plugins/VoxShift/src/LowLatencyVoiceEngine.h)
- [Reproducible preparation adapter](prepare_overlay.py)
- [Source identities and preserved preparation sections](source-proposal.json)
- [API draft](docs/TARGET_AC_POWER_API.md)
- [Developer draft](docs/TARGET_AC_POWER_DEVELOPMENT.md)
- [Unexecuted validation plan](docs/TARGET_AC_POWER_VALIDATION.md)
- [Next causal isolation recommendation](CAUSAL_CONTINUITY_REVIEW.md)

The source adapter writes only inside this directory. It verifies the exact
maintained and guarded prototype inputs before creating the overlay/patch and
source receipt. It invokes no compiler, audio decoder, renderer, host or device
tool. Earlier prototype sources, plans, failures and listening sessions remain
unchanged.
