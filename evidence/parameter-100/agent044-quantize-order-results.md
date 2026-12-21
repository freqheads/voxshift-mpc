# Fractional-Pitch Quantize observations

The six prospective stationary states support `round(input MIDI) + Pitch` for
both the frozen C011-tracker native build and the licensed reference. All six
states per processor resolved through the unchanged independent pitch-family
policy and satisfied the original 20-cent source-law screen.

| Input Hz | Pitch st | Source-law target Hz | Native Hz | Reference Hz |
|---:|---:|---:|---:|---:|
| 223 | -0.4 | 214.9752 | 214.9716 | 215.0292 |
| 223 | 0 | 220.0000 | 219.9956 | 220.0023 |
| 223 | +0.4 | 225.1423 | 225.1390 | 225.2015 |
| 230 | -0.4 | 227.7583 | 227.6961 | 227.7794 |
| 230 | 0 | 233.0819 | 233.0233 | 233.1850 |
| 230 | +0.4 | 238.5299 | 238.4741 | 238.8601 |

Values use the original fixed source-time window plus one freshly measured
neutral delay per processor. Maximum absolute source-law error was 0.473 cents
native and 2.395 cents reference. Maximum native/reference difference was
2.800 cents. The four fractional states differed from the prospectively declared
`round(input MIDI + Pitch)` alternative by 39.565–60.161 cents in the reference.
The raw timing view gave the same screening outcomes.

The unchanged core captured exactly 22 retained outputs: six sonic outputs per
processor plus four impulse contexts and one silence output per processor.
The ten calibration/silence captures were explicit fresh repeat observations.
There were no unavailable states or retries. All 119 original indexed artifacts
were verified; all 22 physical readbacks and archives passed revalidation.
Maximum native physical-control readback error was 0.000002385 units; reference
numeric readbacks were exact, including exact Boolean/enum agreement.

The public numeric report is `agent044-quantize-order-observations.json`.
Complete audio, raw levels/timing, all YIN alternatives, every candidate grid,
both separate target witnesses and verification records remain local. No target
entered observed-family selection; no audio, frequency, gain or alignment was
fitted. This is bounded synthetic stationary evidence, without listening
acceptance, complete tracking qualification or sonic-equivalence claims.
