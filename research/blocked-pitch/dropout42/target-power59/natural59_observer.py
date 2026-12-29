"""Natural/profile observer adapter using the reviewed version1 power include.

Starts from the unchanged169-column/47-birth-field transient57 observer.
It never imports or emits the old39-column power writer.
"""
REASONS=['disabled','proportional','quiet','matched','nonfinite','sourceZero','targetZero',
         'subnormalEnergy','invalidRatio','boostBound','capLimited']
POWER_FIELDS=['frame','slot','generation','N','capture_sample','target_sample','API_available','actual_selector',
              'source_supported_ac','target_supported_ac','source_full_ac','source_removed_ac',
              'requested_scale','applied_scale','reason','measured','qualified']
for kind in ('source','target'):
    for channel in ('l','r'):
        POWER_FIELDS += [kind+'_C1_real_'+channel,kind+'_C1_imag_'+channel,kind+'_peak_magnitude_'+channel]
POWER_FIELDS += ['reason_count_'+reason for reason in REASONS]


def build(original):
    header=r'''#if !defined(VOXSHIFT_TARGET_POWER58_OBSERVER_API) || !defined(VOXSHIFT_NATURAL59_SELECTOR)
#error Explicit_natural59_API_and_actual_selector_required
#endif
#if VOXSHIFT_NATURAL59_SELECTOR != 0 && VOXSHIFT_NATURAL59_SELECTOR != 2
#error Natural59_allows_only_OFF0_or_cap2_never_legacy1
#endif
#if VOXSHIFT_NATURAL59_SELECTOR == 2 && !VOXSHIFT_TARGET_POWER58_OBSERVER_API
#error Cap2_requires_actual59_source_API
#endif
#define VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION 1
#include "mpc_plugin.h"'''
    setup=r'''auto engine=std::make_unique<vox::RealtimeEngine>();auto settings=voxshift_detail::rollingSettings();
#if VOXSHIFT_TARGET_POWER58_OBSERVER_API
        static_assert(VOXSHIFT_TARGET_POWER59_DIAGNOSTIC_SCHEMA==1,"Guarded source59 required");
        require(settings.targetAcPower58==vox::TargetAcPowerPolicy58::preserveExisting,"Default policy must remainOFF");
#if VOXSHIFT_NATURAL59_SELECTOR == 2
        settings.targetAcPower58=vox::TargetAcPowerPolicy58::boundedCarrierStereoMax2;
#endif
        require(int(settings.targetAcPower58)==VOXSHIFT_NATURAL59_SELECTOR,"Actual setup selector differs");
#endif
        require(!settings.stabilizeTargetPhase&&!settings.scaleSourcePhaseResiduals,"Exact phasefalse/false scope required");'''
    changes=[
        ('#include "mpc_plugin.h"',header),
        ('    static bool currentTables(','#include "power59_observer.inc"\n    static bool currentTables('),
        ('std::ofstream transient(tracePath+".transient57",std::ios::binary);',
         'std::ofstream power(tracePath+".power59",std::ios::binary);require(bool(power),"Cannot open power59 sidecar");std::ofstream transient(tracePath+".transient57",std::ios::binary);'),
        ('                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");',
         '                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");\n                require(vox::RealtimeEngineTestAccess::power59(power,*engine,frame),"Cannot write version1 power59 sidecar");'),
        ('        transient.close();require(bool(transient),"Transient57 sidecar close failed");',
         '        power.close();require(bool(power),"Power59 sidecar close failed");\n        transient.close();require(bool(transient),"Transient57 sidecar close failed");'),
        ('auto engine=std::make_unique<vox::RealtimeEngine>();const auto settings=voxshift_detail::rollingSettings();',setup),
        ('require(initial.mode==0&&initial.drive==0.&&initial.mix==1.&&!initial.link&&!initial.bypass,"Original Drive0 full-Mix natural control profile required");',
         'require(initial.mode==0&&initial.drive>=0.&&initial.drive<=1.&&initial.mix>=0.&&initial.mix<=1.&&!initial.link&&!initial.bypass,"Bound actualSDK/primary normalized profile required");'),
    ]
    for old,new in changes:
        if original.count(old)!=1:raise ValueError('Unique unchanged57 observer site required: '+old[:75])
        original=original.replace(old,new,1)
    if len(POWER_FIELDS)!=40 or len(REASONS)!=11:raise ValueError('Version1 requires40 columns and11 reasons')
    if 'std::array<double,39>' in original or '.power58' in original:raise ValueError('Old39 writer must never enter59 observer')
    return original
