"""Port only generation-owned source-read clocks onto exact current2cd.

Source preparation only. No preprocessing, compiler, decoder or renderer.
"""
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
BASE_SHA = "2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e"
OLD = HERE.parent / "source-clock51-consumer01"
OBSERVER = HERE.parent / "transient57/observer57.cpp"
GUARD = r'''// Test-only generation-owned source-read clocks. Default0 is literal current DSP.
#ifndef VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
#define VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK 0
#endif
#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK != 0 && VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK != 1
#error Generation_source_clock_requires_0_or1
#endif
#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || VOXSHIFT_REALTIME_TEST_ACCESS != 1
#error Generation_source_clock_requires_explicit_test_friend
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER || \
    !defined(VOXSHIFT_STUDIO_RENDERER) || VOXSHIFT_STUDIO_RENDERER || \
    !defined(VOXSHIFT_GUIDED_STEREO_RENDERER) || VOXSHIFT_GUIDED_STEREO_RENDERER || \
    !defined(VOXSHIFT_RESEARCH_PAIRED_REAL_FFT) || VOXSHIFT_RESEARCH_PAIRED_REAL_FFT != 1 || \
    !VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP
#error Generation_source_clock_requires_common_profile3_backend6_paired1_heap1_nohybrid
#endif
#if (defined(VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) && VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) || \
    (defined(VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS) && VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS)
#error Generation_source_clock_requires_ordinary_tables_and_generation_reads
#endif
#endif

'''
FIELD = '''#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
        // Raw carrier in cycles; tableSample adds the existing offset once.
        double sourceReadPhase=0.;
#endif
'''
SEED = '''#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
        // All capture acceptance succeeded. The global carrier advanced above;
        // a newborn starts here and first advances on the next ordinary tick.
        generation.sourceReadPhase=inputPhase_;
#endif
'''
ADVANCE = '''#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
        // Distinct valid array slots advance once, even through silent release.
        // The successful-capture seed below occurs after this loop.
        for(auto& generation:generations_)if(generation.valid)
            generation.sourceReadPhase=wrapPhase(generation.sourceReadPhase+generation.sourceHz/rate_);
#endif
'''
RESET = '''#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
            generation.sourceReadPhase=0.;
#endif
'''
READS = '''#elif VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
            const double newSource=readTables?tableSample(current,channel,current.sourceReadPhase,false):0.,
                oldSource=readTables?tableSample(previous,channel,previous.sourceReadPhase,false):0.;
'''


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("One exact current source site required: " + old[:100])
    return text.replace(old, new, 1)


def build(original):
    if hashlib.sha256(original.encode()).hexdigest() != BASE_SHA:
        raise ValueError("Exact current2cd source required")
    text = once(original, "// Optional exact reuse of bit-identical pure control-ratio calculations.\n",
        GUARD + "// Optional exact reuse of bit-identical pure control-ratio calculations.\n")
    text = once(text, "        double targetPhaseOffset=0;\n", "        double targetPhaseOffset=0;\n" + FIELD)
    text = once(text, "        generation.valid=true;generation.id=++nextGeneration_;\n",
        SEED + "        generation.valid=true;generation.id=++nextGeneration_;\n")
    text = once(text, "            generation.valid=false;\n", "            generation.valid=false;\n" + RESET)
    anchor = "        if(useExternal){inputPhase_=external->inputPhase;outputPhase_=external->outputPhase;crossing=external->crossing;}\n"
    text = once(text, anchor, anchor + ADVANCE)
    anchor = "            const double newSource=newSources[std::size_t(channel)],oldSource=oldSources[std::size_t(channel)];\n"
    text = once(text, anchor, anchor + READS)
    # Remove every introduced guarded insertion to prove literal default-OFF
    # text preservation without preprocessing or compiling this proposal.
    back = text
    for section in (GUARD, FIELD, SEED, RESET, ADVANCE, READS):
        if back.count(section) != 1:
            raise ValueError("Unique reversible clock-only insertion required")
        back = back.replace(section, "", 1)
    if back != original:
        raise ValueError("Clock port changed an unapproved original expression")
    return text


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError("Use -I -B")
    original = LIVE.read_text()
    candidate = build(original)
    spec = importlib.util.spec_from_file_location("source_clock63_observer", HERE / "observer63.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    observer = module.build(OBSERVER.read_text())
    for name in ("src", "baseline"):
        (HERE / name).mkdir(exist_ok=True)
    (HERE / "src/LowLatencyVoiceEngine.h").write_text(candidate)
    (HERE / "baseline/LowLatencyVoiceEngine.h").write_text(original)
    (HERE / "observer63.cpp").write_text(observer)
    (HERE / "columns.json").write_bytes((HERE.parent / "production-released-entry56-vocals/columns.json").read_bytes())
    write_json(HERE / "clock-columns.json", dict(columns=module.CLOCK_FIELDS, count=len(module.CLOCK_FIELDS), dtype="native_float64"))
    patch = "".join(difflib.unified_diff(original.splitlines(True), candidate.splitlines(True),
        fromfile="current2cd/LowLatencyVoiceEngine.h", tofile="generation-source-clock/LowLatencyVoiceEngine.h"))
    (HERE / "source-clock.patch").write_text(patch)
    fixture_plan_path = ROOT / "evidence/blocked-pitch/dropout42/prediction60-completion-plan06/plan.json"
    fixture_result_path = ROOT / "evidence/blocked-pitch/dropout42/prediction60-completion-run02/result.json"
    if sha256(fixture_plan_path) != "7c551aa25c1ee0e006f41219210adda676c8754b538a8a59ad40abdd1fab3bc6" or sha256(fixture_result_path) != "a00328b3f5edc7377137753be115c67d8ab331669a1cd68d89c521303ef7dd09":
        raise ValueError("Exact completed synthetic fixture ancestry required")
    fixture_plan = json.loads(fixture_plan_path.read_text())
    fixture_result = json.loads(fixture_result_path.read_text())
    source = dict(schema="voxshift-current-generation-source-clock-source-v1", status="source_only_no_preprocess_compile_audio_or_execution",
        baseline=identity(HERE / "baseline/LowLatencyVoiceEngine.h"), maintained_input=identity(LIVE),
        candidate=identity(HERE / "src/LowLatencyVoiceEngine.h"), generator=identity(__file__),
        observer=identity(HERE / "observer63.cpp"), observer_generator=identity(HERE / "observer63.py"),
        observer_baseline=identity(OBSERVER), columns=identity(HERE / "columns.json"), clock_columns=identity(HERE / "clock-columns.json"),
        contract=identity(HERE / "CONTRACT.md"), prospective_plan=identity(HERE / "PROSPECTIVE_PLAN.md"),
        historical_mechanism_only=[identity(OLD / "source-clock51.patch"), identity(OLD / "CONTRACT.md")],
        controlled_fixtures=dict(plan=identity(fixture_plan_path), result=identity(fixture_result_path),
            archived_adapter=identity(fixture_plan_path.parent / "experiment60.used.py"),
            recipes=fixture_plan["synthetic"], actual_inputs={row["id"]:row["input"] for row in fixture_result["synthetic"]},
            flags=fixture_plan["flags"], runtime_source_commit=fixture_plan["runtime_source_commit"], tools=fixture_plan["tools"],
            normalized_controls=fixture_plan["fixtures"][0]["normalized_controls"],
            roles=["literal2cd", "newOFF0", "newON1"], builds=6, captures=15, suggested_outer_seconds=180),
        macro="VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK", default=0, field_present_only_when_enabled=True,
        reverse_insertions_exact_baseline_sha256=BASE_SHA,
        lifecycle="Advance distinct valid slots once after unchanged global phase advancement; seed at successful capture commit; newborn first advances next tick; reset0; no elapsed-time reconstruction",
        retained="Current capture basis/geometry; target reads; global phases; tracker/selector;70..15000Hz analysis; released56; gain/voicing laws and heap setup",
        outcome_dependencies="Source reads, inModel, correlation/reference/gain, innovation and gain-dependent periodic/wet/output may change",
        no_new_shared_mechanism=True, no_refined_selector_override=True, no_other_candidate=True,
        no_maintained_files_written=True, compile_or_render_authorized=False)
    write_json(HERE / "source-plan.json", source)
    print(json.dumps(identity(HERE / "source-plan.json")))


if __name__ == "__main__":
    main()
