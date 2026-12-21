# Agent085 bounded settled-Formant supplement

Declared before these new source copies/builds/captures. The completed 110-case
audit tested fresh-reset endpoint/intermediate mapping and automated Pitch, but
did not test the separately requested one-second settled Formant automation.
Its artifacts and results remain unchanged. This supplement adds 30 new cases;
it does not repeat or replace a prior successful case.

Targets T005/T084, 48 kHz, Pitch {-12,0,+12} by target Formant
{-12,-6,0,+6,+12}. Existing host controls/readback specify the target. Test-only
per-sample Controls start at the opposite Formant (target zero starts at +12)
for one second, then adopt the target through the existing frame smoothing.
At t=2.05 seconds plus the fixed N output delay, admit the same copied stable
grain for two adjacent actual tick calls. Record actual grainSample ratio and
actual historySample q arguments. This is more than one second after the event.
Require both ratio extrema within 1e-6 of 2^(Formant/12), actual same-grain
dq/dt equal to that observed ratio within 1e-8, zero q-argument mismatch, finite
equal-length audio and all previously declared native state safety checks.

Keep the original audit script and projects immutable. New instrumentation
copies and manifests live under a fresh supplemental root. The supplemental
observer additionally counts grainSample calls without any nonzero triangle
support, to quantify inherited zero-extension during these two models' normal
acquisition/release. This is descriptive and receives no onset-quality pass
claim. The 48 previously completed transition rows did not retain that counter.

No change to candidate DSP source, declaration or generator is requested.
The only changes are test schedule/measurement and counters in private copies.
No fidelity, listening, hardware or general high-rate support claim follows.
