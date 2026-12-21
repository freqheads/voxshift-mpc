# Public source provenance findings

Verified sources support **lineage and documented controls**, not an identified Little AlterBoy DSP algorithm.

- [Little AlterBoy User’s Guide](https://www.soundtoys.com/wp-content/uploads/Little-AlterBoy-Manual.pdf), Soundtoys, ©2019, PDF p.3: explicitly “inspired by PurePitch” and a tube saturation model from Decapitator. Specifies clean monophonic vocal tracks. PDF p.4 says Link couples pitch and formant, producing sound “similar to that of a sample speeding up or slowing down.” That is a behavioral description, not proof of implementation.
- [Little AlterBoy product page](https://www.soundtoys.com/product/little-alterboy/), Soundtoys, “History in the Re-Making”: H3000 team → Wave Mechanics → PurePitch TDM. Wording “distilled all of that knowledge” does not say the H3000 algorithm is reused.
- [Plugged-in to the H3000](https://www.soundtoys.com/plugged-in-h3000/), Soundtoys, October 3, 2016: Ken Bogdanowicz designed effects algorithms/presets and Eventide’s first intelligent pitch shifter; Bob Belcher designed circuits and wrote most code. Describes Crescent Engineering → Wave Mechanics → Soundtoys. Stronger developer-role provenance, no Little AlterBoy algorithm disclosure.
- [Riffing on Legends](https://www.soundtoys.com/riffing-on-legends/), Soundtoys, November 7, 2016: corroborates H3000 developer team and creative lineage only.

Two verified Eventide patent records are **historical prior art only**:

- [US4464784A, Pitch changer with glitch minimizer](https://patents.google.com/patent/US4464784A/en), Anthony M. Agnello; Eventide Clockworks; published August 7, 1984. Describes selecting splice points by comparing/autocorrelating stored, time-displaced signal segments. No verified bridge to PurePitch or Little AlterBoy.
- [US4369336A, Method and apparatus for producing two complementary pitch signals without glitch](https://patents.google.com/patent/US4369336A/en), Anthony Agnello; Eventide Clockworks. Also no verified bridge to PurePitch or Little AlterBoy.

No verified PurePitch technical manual, DART description, PSOLA attribution, granular-cycle attribution, or named Soundtoys/Bogdanowicz/Belcher patent was found. Do not claim any of these. Exact inventor/company patent searches returning zero results are inconclusive. Search engines were gated or unusable; the Digidesign archive returned HTTP 526. Guessed manual URLs returning 404 are not evidence of documents.

Local source copies, full manual extraction, and SHA-256 provenance are recorded in public-sources.json. Work stayed in this temporary research directory and did not inspect protected DSP text, alter models, or run private evaluation.
