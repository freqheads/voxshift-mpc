"""Separate source-only continuous-cap59 overlay; preserves every58 artifact."""
from pathlib import Path
import difflib, hashlib, json

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BASE=ROOT/'research/blocked-pitch/dropout42/target-power58/src/LowLatencyVoiceEngine.h'
BASE_SHA='2a624c98366a528a84a2971655a65459b80d7d89788544a04edd9cdb89c71eaf'


def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unique frozen58 site required: '+old[:100])
    return text.replace(old,new,1)


def build(original):
    if hashlib.sha256(original.encode()).hexdigest()!=BASE_SHA:raise ValueError('Exact frozen58 required')
    text=once(original,'#include <stdexcept>\n',
        '#include <stdexcept>\n\n'
        '// Private diagnostic schema only. Normal non-observer builds require\n'
        '// no extra definition. Reject the old39-column observer BEFORE it can\n'
        '// copy eleven reason counters into a ten-counter output buffer.\n'
        '#define VOXSHIFT_TARGET_POWER59_DIAGNOSTIC_SCHEMA 1\n'
        '#if defined(VOXSHIFT_TARGET_POWER58_OBSERVER_API) && VOXSHIFT_TARGET_POWER58_OBSERVER_API\n'
        '#if !defined(VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION) || VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION != 1\n'
        '#error Target_power59_observer_requires_explicit_version1_11counters_40columns\n'
        '#endif\n'
        '#endif\n')
    text=once(text,
        'enum class TargetAcPowerPolicy58 { preserveExisting=0, matchedCarrierStereoMax2=1 };',
        '// Candidate59 selector2 is the new ON policy. Selector1 remains only\n'
        '// an isolated negative-control compatibility path, never a release.\n'
        'enum class TargetAcPowerPolicy58 { preserveExisting=0, matchedCarrierStereoMax2=1, boundedCarrierStereoMax2=2 };')
    text=once(text,'    subnormalEnergy,invalidRatio,boostBound,count',
        '    subnormalEnergy,invalidRatio,boostBound,capLimited,count')
    text=once(text,
        '        return settings_.targetAcPower58==TargetAcPowerPolicy58::matchedCarrierStereoMax2&&P!=F;',
        '        return (settings_.targetAcPower58==TargetAcPowerPolicy58::matchedCarrierStereoMax2\n'
        '            ||settings_.targetAcPower58==TargetAcPowerPolicy58::boundedCarrierStereoMax2)&&P!=F;')
    text=once(text,
        '        // Preserve alpha=1 on an unqualified case; this is NOT min(alpha,2).\n'
        '        if(result.requestedScale>2.){result.reason=TargetAcPowerReason58::boostBound;return result;}',
        '        // Selector2 is continuous at the valid upper boundary: cap the\n'
        '        // target AC scalar at2, without claiming exact equal power. All\n'
        '        // earlier invalid/zero/subnormal guards retain safe alpha1.\n'
        '        if(result.requestedScale>2.){\n'
        '            if(settings_.targetAcPower58==TargetAcPowerPolicy58::boundedCarrierStereoMax2){\n'
        '                result.appliedScale=2.;result.reason=TargetAcPowerReason58::capLimited;result.qualified=false;return result;\n'
        '            }\n'
        '            // Old58 selector1 is retained ONLY as a negative control.\n'
        '            result.reason=TargetAcPowerReason58::boostBound;return result;\n'
        '        }')
    text=once(text,
        '            &&settings.targetAcPower58!=TargetAcPowerPolicy58::matchedCarrierStereoMax2)\n',
        '            &&settings.targetAcPower58!=TargetAcPowerPolicy58::matchedCarrierStereoMax2\n'
        '            &&settings.targetAcPower58!=TargetAcPowerPolicy58::boundedCarrierStereoMax2)\n')
    return text


def main():
    original=BASE.read_text();candidate=build(original)
    (HERE/'baseline/LowLatencyVoiceEngine.h').write_text(original)
    (HERE/'src/LowLatencyVoiceEngine.h').write_text(candidate)
    patch=''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),fromfile='frozen58/LowLatencyVoiceEngine.h',tofile='continuous-cap59/LowLatencyVoiceEngine.h'))
    (HERE/'continuous-cap59.patch').write_text(patch)
    print(json.dumps(dict(baseline_sha256=BASE_SHA,candidate_sha256=hashlib.sha256(candidate.encode()).hexdigest(),patch_bytes=len(patch))))


if __name__=='__main__':main()
