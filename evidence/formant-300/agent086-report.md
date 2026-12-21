# Agent 086: public binary metadata review

All 105 bundle files match the saved reference identity: True. Executable SHA-256: `324d40e5e6106ab8c581aa7cf327e57a620e7fbb729385a386ed73e192446a75`.

Public bundle metadata: `{"CFBundleExecutable": "LittleAlterBoy", "CFBundleIdentifier": "com.soundtoys.vst3.LittleAlterBoy", "CFBundleName": "LittleAlterBoy", "CFBundlePackageType": "BNDL", "CFBundleShortVersionString": "5.5.4.18982 Authorization: LittleAlterBoy", "CFBundleSupportedPlatforms": ["MacOSX"], "CFBundleVersion": "5.5.4.18982"}`. Architectures: x86_64 arm64. DSP Lab ordinary symbol inspection produced 16 defined external symbol lines, preserved in report.json. Exports provide wrapper/factory names, not named DSP implementations.

The prior protected/non-readable code boundary remains in effect. No code disassembly was retried, and no protected text, licensing, DRM, debugger, memory dump, hooks, patches, unpacking or protection-weakness inspection was performed. Archived exposed DSP labels were reused because the executable is unchanged.

GrainShift, GrainShiftVoice, PitchDetect and epoch/window/motif names support only hypotheses. They cannot establish equations, table contents, interpolation, window shape, active path or exact algorithm. The recorded phase observations and two-phase decomposition likewise do not prove operator identity. Allowed static metadata cannot identify the algorithm.

Next normal I/O observables are complex harmonic phase versus input phase/f0, carrier-phase-dependent transient responses, voiced/noise settling, formant-step settling in seconds versus periods, and stereo coupling. No new audio, private F300 work, candidate edits, or commits were performed.
