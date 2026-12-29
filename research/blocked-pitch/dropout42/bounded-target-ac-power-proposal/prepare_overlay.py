"""Prepare an isolated VoxShift source proposal; never mutate maintained files.

This adapter owns only the explicit plugin API cleanup and renderer policy.
It renders no audio, invokes no compiler and changes no dependency pin.
"""
from pathlib import Path
import difflib
import hashlib
import json


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SOURCE = ROOT / "research/blocked-pitch/dropout42/target-power59/src/LowLatencyVoiceEngine.h"
LIVE = ROOT / "plugins/VoxShift/src/LowLatencyVoiceEngine.h"
RENDERER = ROOT / "plugins/VoxShift/src/VoxShiftRenderer.h"
SOURCE_PLAN = ROOT / "research/blocked-pitch/dropout42/target-power59/source-plan.json"
SOURCE_SHA = "c7da13ba55883916b1a7386537cef2ef112a44de2d80a8dd74bd41a4bedc2a84"
LIVE_SHA = "2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("One exact source site required: " + old[:100])
    return text.replace(old, new, 1)


def between(text, start, end):
    if text.count(start) != 1:
        raise ValueError("One exact preserved section required: " + start[:100])
    return text.split(start, 1)[1].split(end, 1)[0]


def clean_engine(original):
    if sha(original.encode()) != SOURCE_SHA:
        raise ValueError("Exact guarded prototype input required")
    text = once(original,
        "// Private diagnostic schema only. Normal non-observer builds require\n"
        "// no extra definition. Reject the old39-column observer BEFORE it can\n"
        "// copy eleven reason counters into a ten-counter output buffer.\n"
        "#define VOXSHIFT_TARGET_POWER59_DIAGNOSTIC_SCHEMA 1\n"
        "#if defined(VOXSHIFT_TARGET_POWER58_OBSERVER_API) && VOXSHIFT_TARGET_POWER58_OBSERVER_API\n"
        "#if !defined(VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION) || VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION != 1\n"
        "#error Target_power59_observer_requires_explicit_version1_11counters_40columns\n"
        "#endif\n"
        "#endif\n",
        "// Private diagnostic opt-in; ordinary builds need no observer macro.\n"
        "// A writer must bind this schema and the actual status-count shape.\n"
        "#define VOXSHIFT_TARGET_AC_POWER_DIAGNOSTIC_SCHEMA 1\n"
        "#if defined(VOXSHIFT_TARGET_AC_POWER_OBSERVER_API) && VOXSHIFT_TARGET_AC_POWER_OBSERVER_API\n"
        "#if !defined(VOXSHIFT_TARGET_AC_POWER_OBSERVER_VERSION) || VOXSHIFT_TARGET_AC_POWER_OBSERVER_VERSION != 1\n"
        "#error Target_AC_power_observer_requires_explicit_version1\n"
        "#endif\n"
        "#endif\n")
    text = once(text,
        "// Isolated candidate58: optional NEW target-level design, never default on.\n"
        "// One scalar preserves the supported source-carrier AC spectral energy across\n"
        "// both channels. This is not an output loudness or pulse-removal guarantee.\n"
        "// Candidate59 selector2 is the new ON policy. Selector1 remains only\n"
        "// an isolated negative-control compatibility path, never a release.\n"
        "enum class TargetAcPowerPolicy58 { preserveExisting=0, matchedCarrierStereoMax2=1, boundedCarrierStereoMax2=2 };",
        "// Target-carrier AC policy. One bounded positive scalar is shared by both\n"
        "// channels; DC is untouched. This is not an output loudness guarantee.\n"
        "enum class TargetAcPowerPolicy { preserveExisting=0, boundedCarrierStereo=1 };")
    text = once(text,
        "    subnormalEnergy,invalidRatio,boostBound,capLimited,count",
        "    subnormalEnergy,invalidRatio,capLimited,count")
    text = once(text,
        "        return (settings_.targetAcPower58==TargetAcPowerPolicy58::matchedCarrierStereoMax2\n"
        "            ||settings_.targetAcPower58==TargetAcPowerPolicy58::boundedCarrierStereoMax2)&&P!=F;",
        "        return settings_.targetAcPowerPolicy==TargetAcPowerPolicy::boundedCarrierStereo&&P!=F;")
    text = once(text,
        "        // Selector2 is continuous at the valid upper boundary: cap the\n"
        "        // target AC scalar at2, without claiming exact equal power. All\n"
        "        // earlier invalid/zero/subnormal guards retain safe alpha1.\n"
        "        if(result.requestedScale>2.){\n"
        "            if(settings_.targetAcPower58==TargetAcPowerPolicy58::boundedCarrierStereoMax2){\n"
        "                result.appliedScale=2.;result.reason=TargetAcPowerReason58::capLimited;result.qualified=false;return result;\n"
        "            }\n"
        "            // Old58 selector1 is retained ONLY as a negative control.\n"
        "            result.reason=TargetAcPowerReason58::boostBound;return result;\n"
        "        }",
        "        // The valid upper boundary is continuous. Capping does not claim\n"
        "        // equal source power; earlier invalid-energy guards retain1.\n"
        "        if(result.requestedScale>2.){\n"
        "            result.appliedScale=2.;result.status=TargetAcPowerStatus::capLimited;result.qualified=false;return result;\n"
        "        }")
    text = once(text,
        "        if(settings.targetAcPower58!=TargetAcPowerPolicy58::preserveExisting\n"
        "            &&settings.targetAcPower58!=TargetAcPowerPolicy58::matchedCarrierStereoMax2\n"
        "            &&settings.targetAcPower58!=TargetAcPowerPolicy58::boundedCarrierStereoMax2)\n"
        "            throw std::invalid_argument(\"Invalid target AC power58 policy\");",
        "        if(settings.targetAcPowerPolicy!=TargetAcPowerPolicy::preserveExisting\n"
        "            &&settings.targetAcPowerPolicy!=TargetAcPowerPolicy::boundedCarrierStereo)\n"
        "            throw std::invalid_argument(\"Invalid target AC power policy\");")
    replacements = {
        "TargetAcPowerPolicy58": "TargetAcPowerPolicy",
        "TargetAcPowerReason58": "TargetAcPowerStatus",
        "TargetAcPowerObservation58": "TargetAcPowerObservation",
        "boundedCarrierStereoMax2": "boundedCarrierStereo",
        "targetAcPowerReasonCounts58_": "targetAcPowerStatusCounts_",
        "settings_.targetAcPower58": "settings_.targetAcPowerPolicy",
        "settings.targetAcPower58": "settings.targetAcPowerPolicy",
        "TargetAcPowerPolicy targetAcPower58=": "TargetAcPowerPolicy targetAcPowerPolicy=",
        "targetAcPowerRequested58": "targetAcPowerRequested",
        "finishTargetAcPower58": "finishTargetAcPower",
        "applyTargetAcPower58": "applyTargetAcPower",
        "measureOrdinaryTargetAcPower58": "measureOrdinaryTargetAcPower",
        "targetAcPower58": "targetAcPower",
        "TargetAcPowerStatus reason=": "TargetAcPowerStatus status=",
        ".reason": ".status",
        "measurePower58": "measurePower",
        "sourceFullAc58": "sourceFullAc",
        "sourceAc58": "sourceAc",
        "targetAc58": "targetAc",
        "power58": "power",
        "target58": "target",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    if any(token in text for token in (
        "Power58", "Power59", "POWER58", "POWER59", "power58", "target58",
        "Ac58", "matchedCarrierStereoMax2", "boostBound", "selector1", "Selector1",
    )):
        raise ValueError("Numbered/obsolete target-power API remains")
    return text



def main():
    source = SOURCE.read_text()
    live = LIVE.read_text()
    renderer = RENDERER.read_text()
    if sha(live.encode()) != LIVE_SHA:
        raise ValueError("Maintained engine changed; inspect before preparing overlay")
    plan = json.loads(SOURCE_PLAN.read_text())
    engine = clean_engine(source)
    # Current listening feedback still reports pulsing. Keep automatic selection OFF.
    next_renderer = renderer
    sections = {
        "heap_default_and_scope_guard": (
            "// Setup-only heap scratch is an explicit first-trial research selection.\n",
            "// Optional exact reuse of bit-identical pure control-ratio calculations.\n"),
        "heap_reader_preparation": (
            "#if VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP\n#if VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS\n",
            "        dsp_lab::runtime::RollingYinConfig config;\n"),
        "heap_cache_preparation": (
            "#if VOXSHIFT_RUNTIME_PROFILE >= 3\n#if VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP\n",
            "        reset();\n"),
    }
    preserved = {}
    for name, (start, end) in sections.items():
        a, b, c = (between(x, start, end) for x in (live, source, engine))
        if not (a == b == c):
            raise ValueError("Preserved heap preparation delta changed: " + name)
        preserved[name] = dict(sha256=sha(a.encode()), bytes=len(a.encode()))
    studio_start = "#if VOXSHIFT_STUDIO_RENDERER\n#include \"VoiceEngine.h\"\n"
    studio_end = "#else\n#if VOXSHIFT_GUIDED_STEREO_RENDERER\n"
    if between(renderer, studio_start, studio_end) != between(next_renderer, studio_start, studio_end):
        raise ValueError("Studio include/prepare branch changed")
    files = {
        "plugins/VoxShift/src/LowLatencyVoiceEngine.h": (live, engine),
    }
    outputs = []
    for relative, (before, after) in files.items():
        destination = HERE / "overlay" / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(after)
        patch = "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
            fromfile="a/" + relative, tofile="b/" + relative))
        patch_path = HERE / (Path(relative).name + ".patch")
        patch_path.write_text(patch)
        outputs.append(dict(path=str(destination.relative_to(ROOT)), sha256=sha(after.encode()),
            base_sha256=sha(before.encode()), bytes=len(after.encode()), patch=str(patch_path.relative_to(ROOT))))
    receipt = dict(status="source_proposal_only_not_compiled_or_rendered", source_prototype_sha256=SOURCE_SHA,
        maintained_engine_sha256=LIVE_SHA, renderer_base_sha256=sha(renderer.encode()),
        source_plan_sha256=sha(SOURCE_PLAN.read_bytes()), qualified_definitions=plan["flags"],
        files=outputs, preserved_heap_sections=preserved, studio_branch_unchanged=True,
        automatic_renderer_enablement=False, default_policy="preserveExisting",
        maintained_files_written=False, dependency_pins_changed=False, audio_callbacks=0)
    (HERE / "source-proposal.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
