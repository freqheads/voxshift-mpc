# Selected C finalist own ABI/state audit

All three exact selected compiled own VoxShift VST2 binaries plus B088 and original; direct own ABI only. 48000 Hz, 128-frame processing; fresh instances per invalid control. Synthetic seed-89 finite noise / zeros / impulse only, no private200 data, no vendor ABI or vendor code, no source/model modifications. Functional compatibility and invalid-input safety, not fidelity/listening/hardware qualification. No audio persisted. No normalization, fitting, or latency compensation.

Manifest SHA-256: 550f2e1a010d1d794e83888d32a2224de1381f843e7ad70b3c5d594f415362bd

## C069

Binary SHA-256: `4b51ac69aa5d9e46083191a5c8e5adf602d796f1654b2493847b008c96df4e6b`

Checks: {"identity": true, "abi": true, "parameter_order": true, "automation_flags": true, "finite_control_readback": true, "preset_routes": true, "edited_state_byte_exact": true, "cross_instance_state": true, "legacy_restore": true, "reported_latency": true, "dry_bypass_within_1e_6": true, "dry_bypass_bit_exact": false, "invalid_controls_strict_finite_readback": false, "invalid_controls_finite_audio": false, "nonfinite_audio_input": true}

State: {"restore_return": 1, "bytes": 184, "sha256": "f8cecf1cbb49a28ec51c0b46f5bf79e02446e8293c547c7b3192acd5c5d0c1d5", "readback_exact": true, "program": 1, "bytes_exact": true}; fresh instance: {"restore_return": 1, "readback_exact": true, "bytes_exact": true, "program": 1}; legacy: {"restore_return": 1, "first_eight_exact": true}

Impulse: {"wet": {"reported_latency": 2417, "peak_index": 2419, "peak_amplitude": 0.5590435266494751, "finite": true}, "dry": {"reported_latency": 2417, "peak_index": 2417, "peak_amplitude": 1.0000001192092896, "finite": true}, "bypass": {"reported_latency": 2417, "peak_index": 2417, "peak_amplitude": 1.0, "finite": true}}

## C057

Binary SHA-256: `cc401752fe937ac51d43cd5407766592c8ea91a8947810cc9f1cc6b5dc8fd2ee`

Checks: {"identity": true, "abi": true, "parameter_order": true, "automation_flags": true, "finite_control_readback": true, "preset_routes": true, "edited_state_byte_exact": true, "cross_instance_state": true, "legacy_restore": true, "reported_latency": true, "dry_bypass_within_1e_6": true, "dry_bypass_bit_exact": false, "invalid_controls_strict_finite_readback": false, "invalid_controls_finite_audio": false, "nonfinite_audio_input": true}

State: {"restore_return": 1, "bytes": 184, "sha256": "f8cecf1cbb49a28ec51c0b46f5bf79e02446e8293c547c7b3192acd5c5d0c1d5", "readback_exact": true, "program": 1, "bytes_exact": true}; fresh instance: {"restore_return": 1, "readback_exact": true, "bytes_exact": true, "program": 1}; legacy: {"restore_return": 1, "first_eight_exact": true}

Impulse: {"wet": {"reported_latency": 2417, "peak_index": 2419, "peak_amplitude": 0.5590435266494751, "finite": true}, "dry": {"reported_latency": 2417, "peak_index": 2417, "peak_amplitude": 1.0000001192092896, "finite": true}, "bypass": {"reported_latency": 2417, "peak_index": 2417, "peak_amplitude": 1.0, "finite": true}}

## C053

Binary SHA-256: `db2e8b820a89e1d107546e9a48f94812060b2519493f4dea7ccd0061b92b657c`

Checks: {"identity": true, "abi": true, "parameter_order": true, "automation_flags": true, "finite_control_readback": true, "preset_routes": true, "edited_state_byte_exact": true, "cross_instance_state": true, "legacy_restore": true, "reported_latency": true, "dry_bypass_within_1e_6": true, "dry_bypass_bit_exact": false, "invalid_controls_strict_finite_readback": false, "invalid_controls_finite_audio": false, "nonfinite_audio_input": true}

State: {"restore_return": 1, "bytes": 184, "sha256": "f8cecf1cbb49a28ec51c0b46f5bf79e02446e8293c547c7b3192acd5c5d0c1d5", "readback_exact": true, "program": 1, "bytes_exact": true}; fresh instance: {"restore_return": 1, "readback_exact": true, "bytes_exact": true, "program": 1}; legacy: {"restore_return": 1, "first_eight_exact": true}

Impulse: {"wet": {"reported_latency": 2417, "peak_index": 2419, "peak_amplitude": 0.5590435266494751, "finite": true}, "dry": {"reported_latency": 2417, "peak_index": 2417, "peak_amplitude": 1.0000001192092896, "finite": true}, "bypass": {"reported_latency": 2417, "peak_index": 2417, "peak_amplitude": 1.0, "finite": true}}

## B088

Binary SHA-256: `62289ecd24cfd0305e1af509e57edbec700e2afb92cf2eb63187cc267f21e6bf`

Checks: {"identity": true, "abi": true, "parameter_order": true, "automation_flags": true, "finite_control_readback": true, "preset_routes": true, "edited_state_byte_exact": true, "cross_instance_state": true, "legacy_restore": true, "reported_latency": true, "dry_bypass_within_1e_6": true, "dry_bypass_bit_exact": false, "invalid_controls_strict_finite_readback": false, "invalid_controls_finite_audio": false, "nonfinite_audio_input": true}

State: {"restore_return": 1, "bytes": 184, "sha256": "f8cecf1cbb49a28ec51c0b46f5bf79e02446e8293c547c7b3192acd5c5d0c1d5", "readback_exact": true, "program": 1, "bytes_exact": true}; fresh instance: {"restore_return": 1, "readback_exact": true, "bytes_exact": true, "program": 1}; legacy: {"restore_return": 1, "first_eight_exact": true}

Impulse: {"wet": {"reported_latency": 2417, "peak_index": 2419, "peak_amplitude": 0.5590435266494751, "finite": true}, "dry": {"reported_latency": 2417, "peak_index": 2417, "peak_amplitude": 1.0000001192092896, "finite": true}, "bypass": {"reported_latency": 2417, "peak_index": 2417, "peak_amplitude": 1.0, "finite": true}}

## original

Binary SHA-256: `eadb738914aed5615521c0cbed55b4fa37dde3699e3309a9470c5170f410d28e`

Checks: {"identity": true, "abi": true, "parameter_order": true, "automation_flags": true, "finite_control_readback": true, "preset_routes": true, "edited_state_byte_exact": true, "cross_instance_state": true, "legacy_restore": true, "reported_latency": true, "dry_bypass_within_1e_6": true, "dry_bypass_bit_exact": false, "invalid_controls_strict_finite_readback": false, "invalid_controls_finite_audio": false, "nonfinite_audio_input": true}

State: {"restore_return": 1, "bytes": 184, "sha256": "f8cecf1cbb49a28ec51c0b46f5bf79e02446e8293c547c7b3192acd5c5d0c1d5", "readback_exact": true, "program": 1, "bytes_exact": true}; fresh instance: {"restore_return": 1, "readback_exact": true, "bytes_exact": true, "program": 1}; legacy: {"restore_return": 1, "first_eight_exact": true}

Impulse: {"wet": {"reported_latency": 2048, "peak_index": 2048, "peak_amplitude": 1.0, "finite": true}, "dry": {"reported_latency": 2048, "peak_index": 2048, "peak_amplitude": 1.0000001192092896, "finite": true}, "bypass": {"reported_latency": 2048, "peak_index": 2048, "peak_amplitude": 1.0, "finite": true}}

## Invalid-control classification

{
  "C069": {
    "same_failure_signature_as_original": true,
    "same_failure_signature_as_B088": true,
    "audio_failure_cases": [
      {
        "input": "nan",
        "parameter": 0,
        "name": "Output"
      },
      {
        "input": "nan",
        "parameter": 5,
        "name": "Drive"
      },
      {
        "input": "nan",
        "parameter": 6,
        "name": "Mix"
      }
    ],
    "nonfinite_readbacks": [
      {
        "input": "nan",
        "parameter": 0,
        "name": "Output"
      },
      {
        "input": "nan",
        "parameter": 1,
        "name": "Pitch"
      },
      {
        "input": "nan",
        "parameter": 2,
        "name": "Formant"
      },
      {
        "input": "nan",
        "parameter": 3,
        "name": "Link"
      },
      {
        "input": "nan",
        "parameter": 4,
        "name": "Mode"
      },
      {
        "input": "nan",
        "parameter": 5,
        "name": "Drive"
      },
      {
        "input": "nan",
        "parameter": 6,
        "name": "Mix"
      },
      {
        "input": "nan",
        "parameter": 7,
        "name": "Bypass"
      },
      {
        "input": "nan",
        "parameter": 8,
        "name": "Output Meter L"
      },
      {
        "input": "nan",
        "parameter": 9,
        "name": "Output Meter R"
      }
    ]
  },
  "C057": {
    "same_failure_signature_as_original": true,
    "same_failure_signature_as_B088": true,
    "audio_failure_cases": [
      {
        "input": "nan",
        "parameter": 0,
        "name": "Output"
      },
      {
        "input": "nan",
        "parameter": 5,
        "name": "Drive"
      },
      {
        "input": "nan",
        "parameter": 6,
        "name": "Mix"
      }
    ],
    "nonfinite_readbacks": [
      {
        "input": "nan",
        "parameter": 0,
        "name": "Output"
      },
      {
        "input": "nan",
        "parameter": 1,
        "name": "Pitch"
      },
      {
        "input": "nan",
        "parameter": 2,
        "name": "Formant"
      },
      {
        "input": "nan",
        "parameter": 3,
        "name": "Link"
      },
      {
        "input": "nan",
        "parameter": 4,
        "name": "Mode"
      },
      {
        "input": "nan",
        "parameter": 5,
        "name": "Drive"
      },
      {
        "input": "nan",
        "parameter": 6,
        "name": "Mix"
      },
      {
        "input": "nan",
        "parameter": 7,
        "name": "Bypass"
      },
      {
        "input": "nan",
        "parameter": 8,
        "name": "Output Meter L"
      },
      {
        "input": "nan",
        "parameter": 9,
        "name": "Output Meter R"
      }
    ]
  },
  "C053": {
    "same_failure_signature_as_original": true,
    "same_failure_signature_as_B088": true,
    "audio_failure_cases": [
      {
        "input": "nan",
        "parameter": 0,
        "name": "Output"
      },
      {
        "input": "nan",
        "parameter": 5,
        "name": "Drive"
      },
      {
        "input": "nan",
        "parameter": 6,
        "name": "Mix"
      }
    ],
    "nonfinite_readbacks": [
      {
        "input": "nan",
        "parameter": 0,
        "name": "Output"
      },
      {
        "input": "nan",
        "parameter": 1,
        "name": "Pitch"
      },
      {
        "input": "nan",
        "parameter": 2,
        "name": "Formant"
      },
      {
        "input": "nan",
        "parameter": 3,
        "name": "Link"
      },
      {
        "input": "nan",
        "parameter": 4,
        "name": "Mode"
      },
      {
        "input": "nan",
        "parameter": 5,
        "name": "Drive"
      },
      {
        "input": "nan",
        "parameter": 6,
        "name": "Mix"
      },
      {
        "input": "nan",
        "parameter": 7,
        "name": "Bypass"
      },
      {
        "input": "nan",
        "parameter": 8,
        "name": "Output Meter L"
      },
      {
        "input": "nan",
        "parameter": 9,
        "name": "Output Meter R"
      }
    ]
  }
}

Dry/bypass delayed finite noise differs by at most 5.960464477539063e-08 / 1.4901161193847656e-08 respectively for all five binaries. Within preserved 1e-6 acceptance; not bit exact, inherited from original and B088.

Functional ABI/state/preset/finite control gates reported individually. Strict invalid-control safety fails if any nonfinite readback or audio occurs; inherited defects remain blockers for a strict gate and are not repaired in frozen models.

Script SHA-256: ca6302d6c93e824ceeb2268b32d8ffcf8d69551d27e7b456efd2865cd21dbdb8