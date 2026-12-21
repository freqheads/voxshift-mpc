# Agent040: owned-shaper analytic antialias audit

Source/math only; no implementation, runtime, audio or alias acceptance claim.

For frozen smoothed Drive d, write s(x)=[f(k*x+b)-f(b)]/c.
Production: f(v)=v/(1+|v|), k=1+24d, b=.12d, c=1+2d, t=d.
C035: f=tanh, t=sqrt(d), b=-.12t; r1 k=1+32d^1.5,
c=1+4.2d^1.9. r2 c=1+4.5d^2.5, G=10^(17.2d/20),
k=c*[1+(G-1)/d]*cosh(b)^2 for d>0. These are owned equations.

Valid primitives are P_R(v)=|v|-log1p(|v|), and
P_T(v)=log(cosh(v)). Thus S(x)=P(k*x+b)/(k*c)-f(b)*x/c
has derivative s(x). Across endpoints v0,v1, the interval-averaged
shaper is ([P(v1)-P(v0)]/(v1-v0)-f(b))/c, with continuous
limit (f(v0)-f(b))/c. P_R is even, not signed; its derivative is
v/(1+|v|) on both sides of zero. It is valid across the cusp.

Recommendation: a separately validated first-order interval-average option,
using double primitive/difference arithmetic and an absolute |v1-v0|<=1e-4
midpoint branch q=f((v0+v1)/2). Evaluate tanh's primitive as
|v|+log1p(exp(-2|v|))-log(2), avoiding cosh overflow. The midpoint
quadrature error is <=(delta v)^2/12 for rational and
<=(delta v)^2/(18*sqrt(3)) for tanh; below this threshold both are
<1e-9 before division by c>=1. These bounds concern local approximation,
not floating-point cancellation elsewhere or measured alias rejection.

Store previous pre-shaper wet x per channel, plus validity. Freeze current
smoothed d for each pair: recompute BOTH endpoint k*x+b values with that d.
Never difference primitives computed at different controls: tiny input delta
would amplify parameter changes. Keep existing once-per-sample 10ms Drive
smoothing before both channels. Reset/prepare invalidate history; first sample
uses point evaluation and seeds x. Advance history even at Drive0/bypass.

Keep identity terms at current x: inner=(1-t)*x+t*s, then the existing
10Hz DC recurrence, then wet=(1-t)*x+t*HP(inner). Do not interval-average
the identity terms or move either blend across the blocker. DC state remains
separate and zeroed by reset. Exact Drive0 output remains x. This option changes
nonlinear-path phase/magnitude (including low-level averaging); fixed latency,
automation, reset, denormals, contraction and sound require separate validation.
Any reusable block belongs in DSP Lab after that work.

Bound inputs (SHA256):
- `plugins/VoxShift/src/VoiceEngine.h`: `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6`
- `comparison/parameter100_drive_candidate.py`: `5ff54866551172ee48947c5efcc79b044051b9c24477f24afcc69e2e7810a6b3`
- `comparison/parameter100_drive_taper.py`: `04490eadb0eb432bace6155ca64c7cd8f63463ff10d4a3de1584fa7a66559d83`
- `evidence/parameter-100/agent035-report.md`: `c494c468a5f0059f3097a905d6b6f68b1bd43baf92bfb96c3aaee8e74a518ce0`
