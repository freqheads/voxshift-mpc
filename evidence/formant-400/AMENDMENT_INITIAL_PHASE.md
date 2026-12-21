# Additional pre-S-development initial-phase control

Declared before any S-family source generation/output or F400 reserved access.
This adds six bounded exploratory declarations to the activation amendment;
it changes none of the frozen80 R sources, outcomes, weights or thresholds.

The previous cold-onset carrier-phase board remains a constraint: reference
harmonics mostly rotate with the input fundamental phase, whereas initial
seeding from an input peak can introduce harmonic-index phase covariance.
The new warm-history board supports retained phase but does not identify the
initial seed. Successful averages cannot settle that structural ambiguity.

For the lowest-primary eligible persistent-clock R parent selected after all80
outcomes (or its lowest-primary exploratory fallback), additionally test a
reset-zero clock across the same three advances and two activation policies.
This is six additional configurations, not another parameter search. All other
parent tracker, period-smoothing, hold, window and density settings stay fixed.

Reset-zero initializes the persistent phase to zero at engine reset and uses a
bounded default220Hz period before acquisition. Integrate frequency from the
first processed sample, including preroll and unvoiced gaps; first acquisition
does not reseed from a waveform peak. Emit marks only while effectively voiced,
with the same fractional crossings, stale-mark pruning, causal interpolation
and declared advance bounds. Code and state-transition tests must precede output.
This combines the new tracker/hold law with an initial condition different from
the R first-peak model; F300's failed global/onset clocks remain retained and
are not presented as newly identified vendor internals.

Combined with the activation amendment, the maximum is30 S declarations:
up to24 activation/advance combinations (up to4 reused exact R controls) plus
six new reset-zero variants. Thus at most26 are new perturbations. All use the
same154-case development endpoint and strict unchanged fresh qualification.
This targeted subset cannot establish the optimal initial phase or sonic identity.
