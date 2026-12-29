"""Read-only extension of the exact full56/transient57 observer.

The old169-column trace and47-column birth sidecar stay byte-for-byte in
schema. Setup-only explicit ON is the experiment; the added friend snapshot
only reads already committed target power/C1 metadata and reason counters.
"""
REASONS=['disabled','proportional','quiet','matched','nonfinite','sourceZero',
         'targetZero','subnormalEnergy','invalidRatio','boostBound']
POWER_FIELDS=['frame','slot','generation','N','capture_sample','target_sample','API_available','explicit_ON',
              'source_supported_ac','target_supported_ac','source_full_ac','source_removed_ac',
              'requested_scale','applied_scale','reason','measured','qualified']
for kind in ('source','target'):
    for ch in ('l','r'):
        POWER_FIELDS += [kind+'_C1_real_'+ch,kind+'_C1_imag_'+ch,kind+'_peak_magnitude_'+ch]
POWER_FIELDS += ['reason_count_'+reason for reason in REASONS]

METHOD=r'''
    static bool power58(std::ostream& output,const RealtimeEngine& e,std::size_t frame) {
        for(std::size_t slot=0;slot<e.generations_.size();++slot){
            const auto& g=e.generations_[slot];if(!g.valid||g.targetSample!=frame)continue;
            std::array<double,39> row{};std::size_t at=0;
            const auto push=[&](double value){row[at++]=value;};
            push(double(frame));push(double(slot));push(double(g.id));push(double(g.tableSize));
            push(double(g.captureSample));push(double(g.targetSample));
            push(double(VOXSHIFT_TARGET_POWER58_OBSERVER_API));push(double(VOXSHIFT_TARGET_POWER58_EXPLICIT_ON));
#if VOXSHIFT_TARGET_POWER58_OBSERVER_API
            const auto& p=g.targetAcPower58;
            push(p.sourceSupportedAc);push(p.targetSupportedAc);push(p.sourceFullAc);push(p.sourceRemovedAc);
            push(p.requestedScale);push(p.appliedScale);push(double(p.reason));push(double(p.measured));push(double(p.qualified));
#else
            for(int i=0;i<9;++i)push(std::numeric_limits<double>::quiet_NaN());
#endif
            for(const auto* c1:{&g.sourceC1,&g.targetC1})for(std::size_t c=0;c<2;++c){
                push(c1->coefficient[c].real());push(c1->coefficient[c].imag());push(c1->peakMagnitude[c]);}
#if VOXSHIFT_TARGET_POWER58_OBSERVER_API
            for(auto count:e.targetAcPowerReasonCounts58_)push(double(count));
#else
            for(int i=0;i<10;++i)push(std::numeric_limits<double>::quiet_NaN());
#endif
            if(at!=row.size())return false;
            output.write(reinterpret_cast<const char*>(row.data()),std::streamsize(sizeof(row)));if(!output)return false;
        }
        return true;
    }
'''


def build(original):
    replacements=[
        ('#include "mpc_plugin.h"',r'''#if !defined(VOXSHIFT_TARGET_POWER58_OBSERVER_API) || !defined(VOXSHIFT_TARGET_POWER58_EXPLICIT_ON)
#error Explicit_natural58_observer_API_and_setup_role_required
#endif
#if VOXSHIFT_TARGET_POWER58_EXPLICIT_ON && !VOXSHIFT_TARGET_POWER58_OBSERVER_API
#error Baseline_source_has_no_new_setup_enum
#endif
#include "mpc_plugin.h"'''),
        ('    static bool currentTables(',METHOD+'    static bool currentTables('),
        ('std::ofstream transient(tracePath+".transient57",std::ios::binary);',
         'std::ofstream power(tracePath+".power58",std::ios::binary);require(bool(power),"Cannot open power58 sidecar");std::ofstream transient(tracePath+".transient57",std::ios::binary);'),
        ('                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");',
         '                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");\n                require(vox::RealtimeEngineTestAccess::power58(power,*engine,frame),"Cannot write power58 sidecar");'),
        ('        transient.close();require(bool(transient),"Transient57 sidecar close failed");',
         '        power.close();require(bool(power),"Power58 sidecar close failed");\n        transient.close();require(bool(transient),"Transient57 sidecar close failed");'),
        ('auto engine=std::make_unique<vox::RealtimeEngine>();const auto settings=voxshift_detail::rollingSettings();',
         r'''auto engine=std::make_unique<vox::RealtimeEngine>();auto settings=voxshift_detail::rollingSettings();
#if VOXSHIFT_TARGET_POWER58_OBSERVER_API
        require(settings.targetAcPower58==vox::TargetAcPowerPolicy58::preserveExisting,"Default58 policy must stayOFF");
#if VOXSHIFT_TARGET_POWER58_EXPLICIT_ON
        settings.targetAcPower58=vox::TargetAcPowerPolicy58::matchedCarrierStereoMax2;
#endif
#endif
        require(!settings.stabilizeTargetPhase&&!settings.scaleSourcePhaseResiduals,"Exact phasefalse/false scope required");'''),
    ]
    for old,new in replacements:
        if original.count(old)!=1:raise ValueError('Unique existing observer-only58 site required: '+old[:75])
        original=original.replace(old,new,1)
    if len(POWER_FIELDS)!=39:raise ValueError('Fixed39-field per-targetcommit sidecar required')
    return original
