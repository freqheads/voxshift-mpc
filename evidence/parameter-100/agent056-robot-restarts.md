# Agent056: Robot restart qualification remains open

Supported source behavior: silence is not a full reset. Production Tracker changes `voiced` only at its analysis cadence (256 decimated samples: 1024 samples/21.33 ms at 48 kHz); rejection leaves its previous Hz stored. `reset()` instead clears history/filter/cadence and sets Hz=220, voiced=false. Engine reset clears channel state and initializes controls. Before voiced acceptance, Robot applies Pitch only; after acceptance its frame law targets MIDI60+Pitch (with the existing +/-36-semitone shift clamp). Stored Hz alone does not engage that anchor.

In r5, an inactive interval sets the channel clock inactive. The next active sample increments generation and reseeds both phases and epochs; source-time generation tags select delayed grains versus aligned fallback. This requires an observed inactive interval: a short physical gap need not produce a tracker-unvoiced decision. Full reset additionally clears trackers, histories, clocks, DC state and observations. These are source consequences, not measured restart continuity.

Existing evidence does not qualify Robot gap/reacquisition behavior. [049](agent049-voicing-report.md) is Quantize BURST: all 28 wholly-off detector windows are unvoiced, but the 20..105.33/40..125.33 ms first-voiced envelopes use 85.33 ms windows and cannot measure internal lock time. [051](agent051-report.md) retained Robot BURST but deferred gap/reacquisition analysis. [053](agent053-report.md) has only 2/384 jointly supported natural output frames and no declared restart event analysis. Neither dropout counts nor reference startup noise establish lock time. Fresh production/grain 178-output matrices are static control captures; they do not close automation or restart continuity.

Next required native sequence: freeze a Mode2/Pitch0 source schedule with supported 110 Hz and 440 Hz steady bodies, declared short and long exact-zero gaps, and a reset only before the continuous sequence. Retain every gap and restart, raw and single-neutral-offset views, both channels, source/voicing alternatives, level/tail/discontinuity observations and existing r5 generation/fallback counters at declared boundaries. Separately compare an explicitly reset restart, retaining its cleared latency history. Use predeclared late stationary family windows; do not turn the stationary 20-cent screen into a dynamic lock-time gate. No render or new host was run here.

SHA256 bindings (relative paths above unless specified):

- `plugins/VoxShift/src/VoiceEngine.h`: `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6`
- `agent060-modes-link-template.h`: `e161f1b9046295fbd1cb769be3dcafada333b024075f0dfbcfa125ab63e7fb29`
- 049 report: `fa741d0cc37624025afca159b9b53633a10a08eee8e47c8c854f6ae22fc09443`
- 051 report: `a4d43e374bab062d111791e5f828f76e940774beb01f79e53bc8ae68098f6570`
- 053 report: `1c2cf6fdf12f0efee8722b8189a152cd77d36fa511ccd94c46fbf9ff7cca0ae2`
