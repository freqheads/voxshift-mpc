# VST3 notification test follow-up

The 100-worker campaign and its exact 38-file publication review bind to
`43b5e466accf20a14b30e18943e96f1c8f8dc10c`. The subsequent change to
`desktop/AdapterTests.cpp` repairs an inherited asynchronous test assumption;
it changes no plugin processing, control implementation, build policy or
audio-quality or production-admission acceptance threshold. All original 38
files remain byte-identical.

At that commit, Linux/macOS runtime CI and MPC builds passed. The macOS VST3
[PR run 51565586096](https://github.com/freqheads/voxshift-mpc/actions/runs/51565586096)
built successfully and passed the 200 exact audio cohorts, state checks and
linked-control tests, then failed the preset-menu host notification assertion.
The original failure is retained in the local campaign records.

Preset selection is synchronous, but the processor publishes its host Program
notification from a 30 Hz message-thread timer. The old test made three fixed
native run-loop calls and then serviced pending timers. In the pinned JUCE
implementation, servicing pending timers does not advance their countdowns;
the background timer thread must first make them due. Those fixed calls did
not establish that the notification had arrived on a loaded runner.

The test now waits for the observable Program notification within a bounded
one-second test timeout while servicing messages and yielding to the timer
thread. Wrong-thread, unexpected, duplicate and out-of-order notifications
still fail. It retains exact event sequences and edited-state byte equality,
and separately asserts that synchronous preset-menu selection reaches the
requested program. This test timeout is unrelated to the audio callback
deadline or algorithmic latency.

Run the maintained adapter checks after building the VST3 test target:

```sh
ctest --test-dir desktop/build -C Release --output-on-failure
```

Use the [build guide](BUILD.md) for the ordinary Studio build or explicit
rolling `paired-session` composition. The original numerical, response and
CPU results keep their original source bindings; a notification-test repair
does not turn failed production-admission gates into passes. See the
[campaign status](THROUGHPUT100_STATUS.md) and
[current-source check](THROUGHPUT_RUNTIME_CHECK.md).
