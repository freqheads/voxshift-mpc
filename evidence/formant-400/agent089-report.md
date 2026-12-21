# Agent 089: frozen finalist neutral, dry, bypass and latency gates

S003, S007 and R067 passed this synthetic functional gate in one campaign: **347 assertions, 135 actual native captures, zero failed assertions and zero failure artifacts**. The unchanged gate script SHA is `385346a87787b62d79e5c943910968dc753942d0fe36e89c7e0dae5954de7537`. The finalist seal SHA is `f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f`.

| Candidate | Native captures | Neutral B088 byte identity | Reported / neutral wet peak (samples) | Dry/bypass delay (samples) | Worst dry source error | Worst bypass source error | Fresh-process repeat byte identity |
|---|---:|---:|---:|---:|---:|---:|---:|
| S003 | 37 | 4/4 | 2417 / 2419 | 2417 | 2.98023224e-08 | 1.49011612e-08 | 5/5 |
| S007 | 37 | 4/4 | 2417 / 2419 | 2417 | 2.98023224e-08 | 1.49011612e-08 | 5/5 |
| R067 | 37 | 4/4 | 2417 / 2419 | 2417 | 2.98023224e-08 | 1.49011612e-08 | 5/5 |

The source mapping tolerance was fixed at `1e-6` absolute before capture. Dry obeys Output; bypass ignores Output. Every capture sets and checks all eight controls through the unchanged VoxShift adapter. Both channels retain the stated impulse delays at blocks 37, 128 and 512, and the tested block outputs are byte identical. Each processor independently measured a neutral wet peak of 2419 samples; the candidate-to-B088 fixed offset is zero for every comparison. Raw and fixed-offset views are both retained. No per-case delay, gain, phase or polarity fit, output normalization, discarded warmup or threshold change was used.

Wet neutral is colored. The 2419-sample wet impulse peak is distinct from the reported 2417-sample latency and the 2417-sample dry/bypass path. Neutral preservation means exact B088 output bytes on impulse, explicit-seed noise, tones and silence. It does not mean transparent input reconstruction. Each finalist preserves B088's inherited neutral-silence startup peak `0.006154760252684355` and RMS `0.0017685018798529522` over the declared 57600-frame capture.

The known-source B088 harness preflight passed 135 assertions across 61 captures. A separate released-original smoke passed 13 assertions across 12 captures at its own 2048-sample reported/measured contract; its silence output was exactly zero. One earlier B088 harness preflight was interrupted when the operator incorrectly set an outer 1000 ms command timeout (exit 124). Its partial directory and interruption record remain intact; the separately named complete harness preflight was disclosed. No finalist run or fidelity case was retried.

The input recipes use 48 kHz stereo float32, noise seed `400089` with sigma `0.0625`, tones at 220/331 Hz with amplitudes 0.125/0.0625, and an impulse of `[0.25, -0.125]` at frame 12000. Each 57600-frame input retains its leading silence and tail. Five intentional fresh-process repeat pairs per finalist cover neutral, dry, bypass and shifted formants +6/-12. Same-instance reset/history belongs to the separate reset gate.

The postrun audit checks the exact 347-row scope, 135 control/readback manifests, 54 raw/fixed comparison records, unchanged native adapter and gate script, and sealed finalist source/archive/binary identities. Full scalar rows and local artifact hashes are in `agent089-report.json`. Local run: `/private/tmp/voxshift-f400-agent089/finalists-once`; log: `/private/tmp/voxshift-f400-agent089/finalists-once.log`. The disclosed interruption is `/private/tmp/voxshift-f400-agent089/preflight-B088/interruption.json`.

No private F400 manifest/audio or vendor binary/capture was accessed. This gate supplies no reference-fidelity, listening or hardware verdict and makes no deployment/default-promotion decision. No sealed source, protocol or archive was edited.
