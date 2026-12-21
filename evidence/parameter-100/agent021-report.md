C010-r3-energy is a compiled, unpromoted C010-family alternative. The only
engine-source change from frozen r2 is `pulseGain=F/P` to
`pulseGain=std::sqrt(F/P)`. The entire source tree and manifest were compared;
query-on/off siblings use identical source and differ only in the observer
export definition. The private ABI remains version 3, 800 bytes, with every
field unchanged. Existing SDK Builder and pinned DSP Lab supplied compilation
and provenance; no host, engine tick, audio/PCM, reference or held-out access
occurred. The inherited r2 comment describing area gain is superseded by the
single expression and this report; it remains unchanged to preserve the exact
one-expression source proof.

The two common analytic motivations expose a real level tradeoff. With Hann
half-support S=T/F and pulse rate P/T, its area is T/F, so the r2 coherent
DC/area law g=F/P makes mean gain g*P/F=1. A source-centered grain has energy
E_base/F under time dilation; neglecting cross-grain energy terms, energy per
time is (P/T)*g^2*E_base/F. The prospective g=sqrt(F/P) holds this quantity
constant. It is an incoherent-energy model, not an RMS normalization guarantee:
voiced coherent overlap can retain cross terms.

For stationary repeating grains, the Fourier arguments, pulse/window shape
and synthesis harmonics remain identical. Every coefficient changes by the
same sqrt(P/F) factor relative to r2, a 10*log10(P/F) dB level shift. A common
offset envelope descriptor therefore cannot prefer either absolute level law.
Nominal gain range narrows from [.25,4] to [.5,2]; high-ratio cases lose level,
reciprocal low-ratio cases gain level. No peak, clipping, aliasing, reference
match or listening claim follows. Time-varying birth gains and fallback edges
prevent treating a whole output as one scalar multiple. At exact P=F=1 the
gain stays exactly 1, preserving the neutral path without a bypass or patch.

The numbered prospective plan proposes nine query/off native pairs: the six
prior r2 cases, plus H250 reciprocal isolated and crossed controls. It preserves
the three public input preparations and levels, timing, masks, 48 kHz/128-frame
host setup and retention rules. It adds no data-driven compensation. Root must
approve the exact plan hash before execution. Source/scalar calibration is
not native output qualification or match proof.
