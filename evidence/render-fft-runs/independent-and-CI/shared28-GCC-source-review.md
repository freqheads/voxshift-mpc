# Shared28 Linux strict-bit failure: source review

The exact-head Linux failure is a real admission failure. Keep shared28, its
installed headers and the current Mac/MPC candidates frozen. The Mac Studio
compatibility result remains limited to its recorded platform and renderer.

This review inspected source and the retained failed-job log. It did not compile
an experiment, change source/tests/workflows/flags, or relax any gate.

## Observed evidence

The retained log is
`/private/tmp/dsp-lab-render28-validation/ci-failed-51735556852.log`, from the
`ubuntu-latest` Python 3.13.18 x64 unit-test step. The root also reports failure
of run 51735562562; that second run's full log was not independently inspected.
The log does not identify the actual C++ compiler/version, target switches,
standard-library implementation or generated instructions.

Only the compiler-default contraction subtests fail. The contraction-off
subtests do not report failures. For the default recipe:

| Contract | Failed cases | Changed observations | Pattern |
| --- | ---: | ---: | --- |
| Finite | 12/160 | 22,918 components | Float N=8; float/double N=2048; both directions and both FZ scopes |
| Bank | 24/320 | 38,186 complex bins | Float/double N=128,1024,4096; both directions and both FZ scopes |

Every failed case uses fixture 1: deterministic nontrivial dyadic real/imaginary
inputs. Impulse, signed-zero, quiet and subnormal fixture cases report no changed
observations. FZ0 and FZ1 produce identical failure counts. Bank table differences
are zero. Both fixtures report zero processing allocations and frees. Preserve
these differences as failures; neither an independent DFT error bound nor equal
tables replaces the exact output gate.

The first finite difference is float N=8, forward, FZ0, bin 1 imaginary:
ordinary `0x3e3142c0`, finite `0x3e3142c4` (log line 317). The final native
summaries are at log lines 481 and 843. Structured case records with original
line numbers are in `evidence.json` beside this report.

## Source explanation and uncertainty

`PreparedRadix2FFT::runPrefix` retains the original combined permutation,
butterfly and inverse-scaling body. Its twiddle multiplication is one
`std::complex` expression. `tryRunFinitePrefix` has a different function body,
guard/control-flow context and four scalar product temporaries followed by two
sums. Those mathematical identities do not specify an identical compiled
contraction boundary to the standard-library complex expression.

The bank has no alternative FFT formula: each recursive owner calls that same
ordinary source body, instantiated for a different capacity. Its dispatch branch
proves `n == Current`, and child preparation receives compile-time `Current`.
The maximum reference has a different capacity/type/context. This permits
different inlining, interprocedural specialization, constant propagation,
vectorization and complex-arithmetic lowering despite identical stored tables.
The failures depend on selected capacities; other capacities, including the
shared maximum-capacity case, match in this log.

The fixtures mark their outer wrappers `noinline`. That prevents ordinary
inlining of those wrappers; it does not establish that GCC cannot clone or
specialize them, propagate constants into an inlined plan method, or choose
different arithmetic in the two method bodies. Literal source-body preservation
is therefore weaker than this compiled output gate.

The evidence strongly supports a contraction-sensitive compiled-arithmetic or
optimization-context difference. It does **not** yet prove which FMA, multiply,
add/subtract, negation, vector lane or compiler pass first differs. In
particular, do not infer an FMA instruction or target FMA support merely from
the `-ffp-contract=off` control passing. The actual compiler/target and code must
be captured. Identical FZ results and normal fixture inputs make a denormal-only
explanation insufficient; zero table differences make root-table rounding an
insufficient explanation.

## Minimal prospective diagnostic, pending root GO

Use a separate disposable source/build tree. Preserve the original failed
binary/case stream and keep both frozen default/off recipes. First reproduce
the unmodified two affected tests with the actual failing GCC toolchain, not
Mac `g++` aliases. Capture compiler path/version/configuration, complete argv,
predefined architecture/FP macros and actual library header paths. The workflow
currently does not print that compiler identity.

Generate assembly plus optimized-tree and IPA constant-propagation diagnostics
from the same unchanged sources and arithmetic flags. Retain source/binary and
dump hashes. Inspect ordinary/finite float capacity2048 N=8 and bank child128
against the maximum8192 route first; these are small, deterministic failures.
Locate the first differing butterfly from complete per-stage bit traces in a
separate diagnostic fixture if assembly alone is insufficient. Keep all stages,
including any successful prefix and the first changed operands/results.

Use three independent diagnostic controls, each clearly labeled and never
substituted for the untouched acceptance fixture:

1. Add GCC `noipa`/`noclone` protection only to diagnostic call wrappers, keeping
   the original headers and floating-point flags unchanged. This tests whether
   the existing `noinline` wrapper is insufficient to hold the call context.
2. Feed the bank dispatch's logical size through an opaque runtime argument in
   a separate diagnostic wrapper. Keep the same actual N, tables, buffers and
   full output comparison. This separates size specialization from table data.
3. In an isolated **finite-only header overlay**, replace only its explicit
   four-product block with the original complex twiddle expression. Leave the
   ordinary body and bank alone. This separates arithmetic expression lowering
   from the guard/call-context difference. Matching here would not qualify the
   current scalar finite optimization or establish any throughput gain.

Do not combine controls initially: their independent outcomes are what identify
the relevant numerical boundary. Compiler diagnostic dump options are for
inspection; the unchanged baseline acceptance compile remains the decision
gate. Do not force contraction off, fast math, reduced precision or relaxed
comparisons to obtain a green result.

## Correction boundary

A specific source correction is not justified without the first divergent
operations or diagnostic outcomes. The smallest prospective code changes are
an opaque **optional-bank-only** dispatch boundary if specialization is proved,
or a finite-only multiplication boundary matching the observed ordinary
lowering if that is proved. Both require new separate candidate source hashes
and the unmodified full finite/bank matrices; neither is accepted by this memo.

If reliable equality would require rewriting or annotating the original
ordinary method or globally changing production FP settings, stop and report
that larger scope. A shared non-capacity-dependent combined kernel would be a
separate design/extraction requiring complete frozen consumer preservation,
not a small repair justified by table equality. Disabling assertions, skipping
GCC, weakening exactness, or reporting only contraction-off success is not a
correction.

After a candidate passes the two original matrices on the failing toolchain,
run their unsafe-build/transaction/counter/allocation/example checks, the full
shared/package gates, and actual affected consumer preservation under its
production compiler context. CPU/deadline measurements and promotion remain
blocked until those gates and current CI are green. A reduced arithmetic count,
assembly instruction count or this source review provides no CPU admission.

## Local tool inventory

`/usr/bin/g++ --version` identifies Apple Clang 21.0.0 for arm64 macOS.
`gcc`/`g++` on PATH are Apple aliases. No real GCC or Linux cross-G++ was found
on PATH or in the inspected Homebrew/common installation roots. A Docker CLI
exists, but no daemon, image, container or compiler was invoked or assumed.
No tool installation or network access was attempted. Use an existing root-owned
Linux environment if one is available, or obtain separate approval for a
prospective reproduction route.
