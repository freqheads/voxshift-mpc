# Shared phase solver: actual and prepared test coverage

Root reported that the unchanged `witness54.cpp` passed in the separately
bounded unit run recorded as `physical54-unit01.json`. That actual test covers
same/h1↔h2 correspondence, coherent antiphase stereo, no-audible reference,
unrelated notes, a genuine lower fundamental, missing target partial,
incoherent stereo and the output-cap null. This author did not run it.

The additional DSP Lab-owned direct API test source is recorded in
`api-test-source-plan.json` and the separate durable test patch. It is NOT YET
COMPILED OR EXECUTED. It covers direct harmonic1/2/64 phase sign/root, positive
and negative nearest roots, input immutability, all-silent/cancelled partials,
quiet versus one-sided missing channels, absolute/relative magnitude endpoints,
invalid harmonic/seed/coefficient/peak and invalid bounds.

This additive test source does not change the frozen shared header, first
shared patch, physical54 source plan, consumer header or pilot. It introduces
no new signal, algorithm, threshold, audio render or natural listening round.
Any execution uses the maintained DSP Lab subprocess/workspace mechanisms and
must keep runtime FP/ownership evidence. Package/publication, full consumer,
ARM, allocation counters and callback deadlines remain separate acceptance.
