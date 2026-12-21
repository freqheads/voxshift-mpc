# C035-r2: SS220-informed common law before compilation

The completed normal-interface SS220 supplement has fourteen retained outputs;
its report SHA256 is `c1493b6e8d23f9bc925f19383b7350355a4761f92848238eb007dc72e8acbfab`.
Its smallest three input peaks, -72/-60/-48 dBFS, reveal nearly17.2*d dB of
reference Drive gain relative to Drive0. The approximately-2.7 dB neutral
offset remains separate. This new actual evidence supersedes r1's inferred
small-signal taper. Preserve r1's source/build/analysis; no r1 audio was hosted.

Freeze revised source equations: d is original smoothed Drive fraction,
t=sqrt(d), G=10^(17.2*d/20), r=1+(G-1)/d for d>0, c=1+4.5*d^2.5,
b=-0.12*t, k=c*r*cosh(b)^2, s=(tanh(k*x+b)-tanh(b))/c,
inner=(1-t)*x+t*s, output=(1-t)*x+t*HP10Hz(inner).
At Drive0, return x and retain outer blend0 exactly. The original blocker,
parameter smoothing and every other control remain. No neutral attenuation is
applied. With HP unity the total derivative is1-d+d*r=G; analytic predictions
retain the real discrete10Hz filter rather than assuming exact unity.

Only two common compression constants were estimated from all42 nonzero-Drive
H1 increment descriptors:24 SS220 points plus18 core D220 points. Bounded
C/q estimates approximately4.484/2.537 are rounded to4.5/2.5. SS220 fixes the
17.2dB common small-signal law; sqrt blend and negative0.12bias are fixed source
choices. Additional bounded fits allowing blend power/shaper fraction are
retained as sensitivity results, with no extra source candidates. No input
level/identity lookup or waveform fitting is introduced.

No source promotion or native audio evaluation is authorized by this document.
Report all absolute and Drive-relative gains, RMS, H2..H8/floors and compression
slopes; retain the high-level H2 deficit and other regressions. This is a
source-only native compilation candidate pending the existing complete Drive
framework, aliases/headroom/CPU checks and listening. Baseline own-source and
C043 remain untouched; derivation uses minimum frozen src+plugin.json and the
existing SDK Builder integration. No new hosts are run.
