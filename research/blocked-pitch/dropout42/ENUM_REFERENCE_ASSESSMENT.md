# Dropout42 analysis-reference enum assessment

The executed frozen role uses `none=0`, `left=1`, `right=2`. The Python join's
`channel + 1` mapping is correct for input channel indices 0 and 1. No correction
to the existing trace report is required, and no existing result was rewritten.

The exact frozen `VoiceAnalysisReference.h:11` declares
`enum class VoiceAnalysisReferenceChannel { none, left, right };`. It is an
explicit plugin enum, not an alias to a shared enum. Its SHA-256 is
`d1b75a7060bb8aea00e400711b677968791e0133ed6bf6dca497135ab615eed4`
(9,479 bytes), matching the installed ARM role's source inventory, the trace
plan, and the actual dependency records for both trace-disabled and
trace-enabled native builds. The current workspace copy also has those bytes.

The frozen `LowLatencyVoiceEngine.h:204` declares the observation field with
that type. Lines 541–542 copy `analysisReference_.observation().selected`
directly into it. The frozen diagnostic probe emits that field as a `double`
without remapping. The Python join treats zero as none and compares the field
to `channel + 1`; those operations therefore preserve the declared meanings.

The installed DSP Lab pin is
`58b0d3df78611089b80d910fad3a3295360c69d2`. No actual shared dependency in either
native build contains `VoiceAnalysisReferenceChannel`, and none of the frozen
build flags redefines that name. The plugin header's shared smoothing include
does not supply a replacement enum. An enum in another checkout or revision
must not be substituted for this frozen source identity.

Existing aggregate trace evidence is consistent with this interpretation:
each of the 18 variant captures reports finite values ranging from 1 to 2,
zero none values, and one channel-value change. At the high-confidence input
reference windows, channel 1 (right) has 202 matching centers for vocal-0 and
271 for vocal-1, with support-matched fractions of 1. Channel 0 has no matching
centers and support-matched fractions of 0. These are existing aggregate
observations, not a newly computed pitch sequence or an independent tracker.

The companion JSON records source and report identities. This assessment used
source reads, hashing, and reads of existing scalar reports only. No phase,
build, rendering, device query, attachment, or restart occurred. No private
audio, dense trace, or private pitch/time sequence was copied into this report.
