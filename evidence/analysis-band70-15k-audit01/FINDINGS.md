# Analysis-only 70 Hz / 15 kHz audit

Run03 passes all 10 filter-response and 60 transport checks across
8/44.1/48/96/192 kHz, mono/stable-energy stereo analysis and both compiler
contraction policies. All 20 neutral cases match each current input sample
bitwise at unity gain, full Mix and zero Drive. All 40 nonidentity ±12 cases
exercise actual periodic processing while retaining exact full-band raw
history samples. Both mono and stereo filter banks use the same coefficients;
the active policy leaves the other filter bank unused.

The coefficient corners are 70 Hz and `min(15000, sampleRate * 0.475)`.
Their magnitude is within the prospectively declared 2e-6 tolerance of
`sqrt(0.5)`, preserving the established `double(float pi)` arithmetic. Lower
and upper off-band attenuation checks pass. At 8 kHz the upper corner is
3.8 kHz; 15 kHz is outside that sample rate's representable band.

The live engine and C++ probe still match run03's recorded hashes. All three
literal postimages containing the earlier 31-line heap-setup patch remain
intact. This audit changes no engine, DSP coefficient, C++ probe or default.
The current docs describe 70 Hz / 15 kHz and explicitly retain the older
80 Hz / 10 kHz measurements as historical evidence.

The two prior attempts remain failures:

| Attempt | Outcome | Correction before the next attempt |
| --- | --- | --- |
| run01 | Compile rejection: backend6 requires paired FFT and cached-read flags | Add the required existing profile flags |
| run02 | Prepare exception: the legacy tracker window is not divisible by 8 | Supply the actual blocked profile's one-low-note-period setting to both test setups |
| run03 | Both builds and all declared checks pass | No DSP threshold or input was changed |

All three attempts report verified temporary-workspace cleanup. The setup
failures neither count as passing DSP cases nor disappear from the evidence.

Before a Python portability edit, exact executed runner/probe copies were
preserved under `analysis-band70-15k-run03/executed-sources`, with hashes checked
against the run03 report. The maintained runner now imports POSIX `resource`
inside `main`, after argument parsing. Importing the module while `resource`
is explicitly unavailable and calling `--help` both pass through DSP Lab's
process API. The execution body remains a native POSIX harness. This import
maintenance did not repeat the 60 DSP cases; executed and maintained source
identities remain distinct.

Full-band preservation here means the analysis filters do not alter written
raw histories, plus exact neutral output for these supplied synthetic samples.
It does not mean a pitch/formant transformation preserves every input spectral
component unchanged. A zero output queue also does not establish transformed
response time, pitch acquisition or physical monitoring latency. Reset followed
by 128 silent samples passes; long unreset Stop/Play recovery was not tested.
There is no CPU, callback-miss, concurrent-project, ARM/MPC, load-crash,
listening or production qualification from this focused check.
