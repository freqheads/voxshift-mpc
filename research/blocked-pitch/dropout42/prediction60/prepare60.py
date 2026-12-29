"""Prepare only the minimal output-only innovation-predictor diagnostics."""
from pathlib import Path
import difflib
import hashlib
import importlib.util
import json
import sys
from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LIVE = ROOT / "plugins/VoxShift/src/LowLatencyVoiceEngine.h"
OBSERVER = HERE.parent / "transient57/observer57.cpp"
LIVE_SHA = "2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e"
GUARD = r'''// Diagnostic output-only source predictor. Default0 retains the literal path.
#ifndef VOXSHIFT_TEST_INNOVATION_PREDICTOR
#define VOXSHIFT_TEST_INNOVATION_PREDICTOR 0
#endif
#if VOXSHIFT_TEST_INNOVATION_PREDICTOR < 0 || VOXSHIFT_TEST_INNOVATION_PREDICTOR > 2
#error Innovation_predictor_diagnostic_requires_0_1_or2
#endif
#if VOXSHIFT_TEST_INNOVATION_PREDICTOR
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || VOXSHIFT_REALTIME_TEST_ACCESS != 1
#error Innovation_predictor_diagnostic_requires_explicit_test_friend
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER || \
    !defined(VOXSHIFT_STUDIO_RENDERER) || VOXSHIFT_STUDIO_RENDERER || \
    !defined(VOXSHIFT_GUIDED_STEREO_RENDERER) || VOXSHIFT_GUIDED_STEREO_RENDERER || \
    !defined(VOXSHIFT_RESEARCH_PAIRED_REAL_FFT) || VOXSHIFT_RESEARCH_PAIRED_REAL_FFT != 1 || \
    !VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP
#error Innovation_predictor_diagnostic_requires_common_rolling_profile3_backend6_paired1_heap1_nohybrid
#endif
#if (defined(VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) && VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) || \
    (defined(VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS) && VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS)
#error Innovation_predictor_diagnostic_requires_ordinary_tables_and_generation_reads
#endif
#endif

'''
PREDICTED = r'''#if VOXSHIFT_TEST_INNOVATION_PREDICTOR == 1
            const double predicted=voicedWeight_*state.modelGain*input[channel];
#elif VOXSHIFT_TEST_INNOVATION_PREDICTOR == 2
            const double predicted=voicedWeight_*input[channel];
#else
            const double predicted=voicedWeight_*state.modelGain*inModel;
#endif'''


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("One exact maintained source site required: " + old[:100])
    return text.replace(old, new, 1)


def build(original):
    if hashlib.sha256(original.encode()).hexdigest() != LIVE_SHA:
        raise ValueError("Exact current maintained engine required")
    candidate = once(original,
        "// Optional exact reuse of bit-identical pure control-ratio calculations.\n",
        GUARD + "// Optional exact reuse of bit-identical pure control-ratio calculations.\n")
    candidate = once(candidate,
        "            const double predicted=voicedWeight_*state.modelGain*inModel;",
        PREDICTED)
    return candidate


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError("Use -I -B")
    original = LIVE.read_text()
    candidate = build(original)
    spec = importlib.util.spec_from_file_location("prediction60_observer", HERE / "observer60.py")
    observer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(observer)
    probe = observer.build(OBSERVER.read_text())
    (HERE / "src").mkdir(exist_ok=True)
    (HERE / "src/LowLatencyVoiceEngine.h").write_text(candidate)
    (HERE / "observer60.cpp").write_text(probe)
    columns_source = HERE.parent / "production-released-entry56-vocals/columns.json"
    (HERE / "columns.json").write_bytes(columns_source.read_bytes())
    patch = "".join(difflib.unified_diff(original.splitlines(True), candidate.splitlines(True),
        fromfile="literal2cd/LowLatencyVoiceEngine.h", tofile="prediction-diagnostic/LowLatencyVoiceEngine.h"))
    (HERE / "prediction.patch").write_text(patch)
    source_plan = dict(schema="voxshift-innovation-predictor-source-v1",
        status="source_only_not_compiled_rendered_or_audio_read", baseline=identity(LIVE),
        candidate=identity(HERE / "src/LowLatencyVoiceEngine.h"), observer_baseline=identity(OBSERVER),
        observer=identity(HERE / "observer60.cpp"), observer_generator=identity(HERE / "observer60.py"),
        generator=identity(__file__), columns=identity(HERE / "columns.json"), contract=identity(HERE / "CONTRACT.md"),
        macro="VOXSHIFT_TEST_INNOVATION_PREDICTOR", default=0,
        policies={"0":"literal W*g*inModel", "1":"W*g*current input", "2":"W*current input"},
        unchanged="inModel and all raw reads; correlation/reference/modelGain; periodic W*g*outModel; source/target tables; tracking/capture/voicing/phases; identity/safety/output chain",
        sidecar=dict(suffix=".prediction60", dtype="native_float64", fields=observer.PREDICTION_FIELDS,
            record_every_frame=True, values="read-only pre-identity/safety-override reconstruction; no shadow DSP state", columns=5),
        metadata_additions=["prediction_selector", "prediction_sidecar_columns"],
        old169_permitted_changes=["innovation_l", "innovation_r", "wet_l", "wet_r", "output_l", "output_r"],
        default0_source_expression_literal=True, no_gain_recurrence_substitution=True,
        no_target_power_or_other_prior_candidate=True, no_maintained_change=True, no_release_claim=True,
        no_CPU_timing_or_device=True, no_listening_key_access=True)
    write_json(HERE / "source-plan.json", source_plan)
    print(json.dumps(identity(HERE / "source-plan.json")))


if __name__ == "__main__":
    main()
