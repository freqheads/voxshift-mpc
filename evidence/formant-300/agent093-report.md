# Rate, block and descriptive native timing measurements

Bounded synthetic rate/block finite-output and block-invariance functional gate; wall timing descriptive only. No reference fidelity, listening, hard realtime or MPC CPU qualification.

Fresh instance per render, no compensation/normalization/alignment, .25s zeros, 1s synthetic tones with10ms linear ramps, .5s tail; source computed independently at each rate.

P001/P002 use fixed8.75/17.5 sample advance qualified for reference comparisons at48k only; other rates functional diagnostics only.

Completed 120 actual native renders. Finite: True. Block byte invariance: True. Binary hashes unchanged: True.

| Binary | Rate Hz | Maximum raw peak | Maximum elapsed/audio duration | Neutral reported latency | Neutral impulse peak offset |
|---|---:|---:|---:|---:|---|
|P001|44100|0.125518054|0.0489625|2417|[2419, 2419]|
|P001|48000|0.127217636|0.052378|2417|[2419, 2419]|
|P001|96000|0.155352324|0.101539|2417|[2419, 2419]|
|P002|44100|0.120925672|0.047657|2417|[2419, 2419]|
|P002|48000|0.122860841|0.0533061|2417|[2419, 2419]|
|P002|96000|0.155352324|0.100114|2417|[2419, 2419]|
|original|44100|0.151045009|0.0382768|2048|[2048, 2048]|
|original|48000|0.162235662|0.0417227|2048|[2048, 2048]|
|original|96000|0.174557611|0.0812213|2048|[2048, 2048]|
|B088|44100|0.128971949|0.0480791|2417|[2419, 2419]|
|B088|48000|0.130417049|0.054024|2417|[2419, 2419]|
|B088|96000|0.155352324|0.0985264|2417|[2419, 2419]|

Wall times include Python transport, instance lifecycle, processing and provenance; concurrent machine load affects them. They are not callback CPU measurements, hard realtime bounds, or MPC device measurements. No reference plugin was loaded and no private input was accessed. No source/model modifications or retuning.
