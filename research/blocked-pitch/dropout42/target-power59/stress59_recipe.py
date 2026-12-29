"""Exact source derivative for the bounded ordinal331 power59 observer.

The original46-column observer and all original rendering expressions remain
literal. A separately versioned40-column sidecar observes actual commits.
"""
from pathlib import Path

HERE=Path(__file__).resolve().parent

def build(original):
    def replace(old,new):
        nonlocal original
        if original.count(old)!=1:raise ValueError('Expected exactly one frozen probe anchor: '+old[:80])
        original=original.replace(old,new)
    replace('#include <LowLatencyVoiceEngine.h>',
        '#define VOXSHIFT_TARGET_POWER58_OBSERVER_API 1\n'
        '#define VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION 1\n'
        '#include <LowLatencyVoiceEngine.h>')
    replace('#include <vector>','#include <vector>\n#include <tuple>\n#include <limits>\n'
        '#ifndef VOXSHIFT_TARGET_POWER59_SELECTOR\n#error Explicit_power59_selector_required\n#endif')
    replace('struct RealtimeEngineTestAccess {','struct RealtimeEngineTestAccess {\n#include "power59_observer.inc"')
    replace('        s.targetAcPower58=VOXSHIFT_TARGET_POWER58_ON?TargetAcPowerPolicy58::matchedCarrierStereoMax2:TargetAcPowerPolicy58::preserveExisting;',
        '#if VOXSHIFT_TARGET_POWER59_SELECTOR == 2\n'
        '        s.targetAcPower58=TargetAcPowerPolicy58::boundedCarrierStereoMax2;\n'
        '#else\n'
        '        s.targetAcPower58=static_cast<TargetAcPowerPolicy58>(VOXSHIFT_TARGET_POWER59_SELECTOR);\n'
        '#endif\n'
        '        require(int(s.targetAcPower58)==VOXSHIFT_TARGET_POWER59_SELECTOR,"Explicit supplied selector required");')
    replace('        engine->prepare(float(rate),s);Controls controls;controls.pitch=pitch;controls.formant=formant;',
        '        engine->prepare(float(rate),s);\n'
        '        require(int(engine->settings_.targetAcPower58)==VOXSHIFT_TARGET_POWER59_SELECTOR,"Prepared selector changed");\n'
        '        Controls controls;controls.pitch=pitch;controls.formant=formant;')
    replace('        require(bool(trace)&&bool(sources)&&bool(births),"Owned observer files required");',
        '        std::ofstream power(prefix+".power59",std::ios::binary);\n'
        '        require(bool(trace)&&bool(sources)&&bool(births)&&bool(power),"Owned observer files required");')
    replace('            trace.write(reinterpret_cast<const char*>(row.data()),sizeof(row));',
        '            trace.write(reinterpret_cast<const char*>(row.data()),sizeof(row));\n'
        '            require(power59(power,e,i),"Version1 power40 sidecar failed");')
    replace('        trace.close();sources.close();births.close();require(bool(trace)&&bool(sources)&&bool(births),"Observer files did not close cleanly");',
        '        trace.close();sources.close();births.close();power.close();require(bool(trace)&&bool(sources)&&bool(births)&&bool(power),"Observer files did not close cleanly");')
    replace('            <<",\\\"external_guidance\\\":false,\\\"CPU_measurement\\\":false}";',
        '            <<",\\\"power_sidecar_version\\\":1,\\\"power_sidecar_columns\\\":40,\\\"power_sidecar_reasons\\\":11,\\\"policy_selector\\\":"<<int(engine->settings_.targetAcPower58)\n'
        '            <<",\\\"external_guidance\\\":false,\\\"CPU_measurement\\\":false}";')
    return original

if __name__=='__main__':
    (HERE/'stress59_probe.cpp').write_text(build((HERE.parent/'target-power58/broad58_probe.cpp').read_text()))
