# F400 agent093: native rates, blocks, latency and resource observations

Completed 800/800 predeclared native renders once across original, B088, S003, S007 and R067. Finite/length-valid: 800; failed renders: 0. Fresh-process repeats: 400/400 exact sample-byte agreements. Blocks 1/37/512/1024 versus 128: 300/300 exact agreements. Functional gate: True; independent coverage/settings/identity audit: True.

The fixed matrix uses rates 32/44.1/48/88.2/96 kHz, blocks 1/37/128/512/1024, Formant −12/0/+12 and two fresh-process repeats. Each rate also has two neutral-impulse renders at block 128. Each 0.75 s input contains 0.125 s leading silence, 0.375 s explicitly seeded harmonic/noise excitation and 0.25 s tail. Seed 400093, exact input/output hashes, checked physical control readbacks and all raw startup/tail samples are retained. No alignment or output normalization.

| Binary | Rate Hz | Reported latency samples | Measured neutral peak offset L/R | Maximum diagnostic peak |
|---|---:|---:|---|---:|
|original|32000|[2048]|[2048, 2048]|0.286098421|
|original|44100|[2048]|[2048, 2048]|0.259564131|
|original|48000|[2048]|[2048, 2048]|0.296608895|
|original|88200|[2048]|[2048, 2048]|0.290323913|
|original|96000|[2048]|[2048, 2048]|0.282422394|
|B088|32000|[2417]|[2419, 2419]|0.131728262|
|B088|44100|[2417]|[2419, 2419]|0.135671511|
|B088|48000|[2417]|[2419, 2419]|0.137350798|
|B088|88200|[2417]|[2419, 2419]|0.172121838|
|B088|96000|[2417]|[2419, 2419]|0.167330533|
|S003|32000|[2417]|[2419, 2419]|0.122993626|
|S003|44100|[2417]|[2419, 2419]|0.132560834|
|S003|48000|[2417]|[2419, 2419]|0.13299337|
|S003|88200|[2417]|[2419, 2419]|0.172121838|
|S003|96000|[2417]|[2419, 2419]|0.204281986|
|S007|32000|[2417]|[2419, 2419]|0.131741986|
|S007|44100|[2417]|[2419, 2419]|0.135681838|
|S007|48000|[2417]|[2419, 2419]|0.137710288|
|S007|88200|[2417]|[2419, 2419]|0.172121838|
|S007|96000|[2417]|[2419, 2419]|0.204281986|
|R067|32000|[2417]|[2419, 2419]|0.137603074|
|R067|44100|[2417]|[2419, 2419]|0.135976717|
|R067|48000|[2417]|[2419, 2419]|0.146960035|
|R067|88200|[2417]|[2419, 2419]|0.172121838|
|R067|96000|[2417]|[2419, 2419]|0.204281986|

Reported latency is consistent across all declared blocks/formants/repeats within every binary/rate. Measured peak offset remains an independent raw observation; measured-minus-reported discrepancies are preserved in JSON.

| Binary | Parent elapsed/audio median at block 1 | At block 128 | At block 1024 | Whole-process post-render high-water RSS range MiB |
|---|---:|---:|---:|---|
|original|0.6599|0.1737|0.1757|32.14–34.00|
|B088|0.6569|0.1911|0.1779|32.41–33.92|
|S003|0.6695|0.1938|0.2058|32.34–33.89|
|S007|0.6625|0.1883|0.1902|32.30–34.02|
|R067|0.7343|0.1999|0.1825|32.27–34.02|

Descriptive offline measurements only. Parent elapsed includes child startup/imports, transport and teardown. Worker render CPU/wall includes existing adapter lifecycle, buffer work and provenance, not isolated native callbacks. macOS ru_maxrss is whole fresh Python-process high-water RSS through the immediate post-render sampling checkpoint, including interpreter, NumPy/DSP Lab, raw stdin/source/result arrays and native plugin. RSS is sampled before final manifest/stdout serialization, so later allocations and final process-lifetime peak are not measured; it is not plugin-only or incremental memory. This sampling limit narrows the predeclared resource description without changing any functional gate. Concurrent machine load included agent096 fresh native validation and agent091 stereo gates. No resource budget, realtime or MPC acceptance claim.

The exact frozen seal SHA is `f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f`. Binary, source, archive/build/framework/SDK and prepared adapter/protocol/runtime identities verify before and after the run. All 800 successful manifests independently match requested rate, block, length, explicit controls/readbacks and uncompensated timing. Maximum normalized control-readback error is 1.9868215e-08.

Synthetic seed 400093 inputs only. No private F400 manifest/audio, reference plugin or protected vendor implementation accessed. No new tuning, exclusions, retries, alignment, normalization, installation or publication. Rates outside 48000 Hz remain functional diagnostics and imply no reference-fidelity qualification. Invalid-control, state, automation, level/tail, listening and hardware qualification remain separate gates.

Detailed scalar evidence: `agent093-report.json`. Local complete case diagnostics: `/private/tmp/voxshift-f400-agent093/finalists-once`; raw report SHA256 `22fea00b1d42de930b09c6b74ed8514cabb3ee41ee3ae84cd7cbde2267d6923f`. No failure was dropped or replaced.
