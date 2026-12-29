"""Extend the existing actual-engine reentry probe with candidate58 controls."""

METHOD=r'''
#if VOXSHIFT_TARGET_POWER58_CANDIDATE && VOXSHIFT_TARGET_POWER58_ON
    static std::string targetPower58(bool& allPassed){
        std::ostringstream out;out<<std::setprecision(17)<<"{\"schema\":\"voxshift-target-power58-firststage-controls-v1\",\"cases\":[";
        unsigned count=0;bool pass=true;
        auto e=std::make_unique<RealtimeEngine>();e->prepare(44100.f,settings());
        const auto numeric=[&](const char* id,double es,double et,double full,double P,double F,
            TargetAcPowerReason58 reason,bool qualified,double applied){
            const auto r=e->finishTargetAcPower58(P,F,es,et,full);
            const bool ok=r.reason==reason&&r.qualified==qualified&&r.appliedScale==applied;
            if(count++)out<<',';out<<"{\"id\":\""<<id<<"\",\"kind\":\"scalar_corner\",\"passed\":"<<(ok?"true":"false")
                <<",\"reason\":"<<int(r.reason)<<",\"qualified\":"<<(r.qualified?"true":"false")<<",\"applied_scale\":"<<r.appliedScale<<'}';pass=ok&&pass;
        };
        using R=TargetAcPowerReason58;
        numeric("quiet",0.,0.,0.,1.,2.,R::quiet,true,1.);
        numeric("boost-exact2",4.,1.,4.,1.,2.,R::matched,true,2.);
        numeric("attenuation-half",1.,4.,1.,1.,2.,R::matched,true,.5);
        numeric("boost-over2",9.,1.,9.,1.,2.,R::boostBound,false,1.);
        numeric("source-zero",0.,1.,1.,1.,2.,R::sourceZero,false,1.);
        numeric("target-zero",1.,0.,1.,1.,2.,R::targetZero,false,1.);
        numeric("nonfinite",std::numeric_limits<double>::infinity(),1.,1.,1.,2.,R::nonfinite,false,1.);
        numeric("subnormal-energy",std::numeric_limits<double>::min()*.5,1.,1.,1.,2.,R::subnormalEnergy,false,1.);
        numeric("ratio-overflow",1.e300,1.e-300,1.e300,1.,2.,R::invalidRatio,false,1.);
        numeric("ratio-underflow",1.e-300,1.e300,1.e-300,1.,2.,R::invalidRatio,false,1.);
        numeric("subnormal-ratio",1.e-300,1.e20,1.e-300,1.,2.,R::invalidRatio,false,1.);
        for(double ratio:{.5,1.,2.})numeric("proportional",1.,0.,1.,ratio,ratio,R::proportional,true,1.);
        // Direct AC scaling tests the actual helper, independently of energy
        // telemetry. DC and unity are byte comparisons, not fitted levels.
        std::array<RealtimeEngine::Complex,8> coefficients{};
        for(std::size_t i=0;i<coefficients.size();++i)coefficients[i]={double(i)+.125,-.25*double(i)};
        const auto original=coefficients;e->applyTargetAcPower58(coefficients.data(),8,.5);
        bool ac=std::memcmp(coefficients.data(),original.data(),sizeof(original[0]))==0;
        for(std::size_t i=1;i<coefficients.size();++i)ac=ac&&coefficients[i]==original[i]*.5;
        const auto half=coefficients;e->applyTargetAcPower58(coefficients.data(),8,1.);
        ac=ac&&std::memcmp(coefficients.data(),half.data(),sizeof(half))==0;
        if(count++)out<<',';out<<"{\"id\":\"direct-ac-dc-unity\",\"passed\":"<<(ac?"true":"false")<<'}';pass=ac&&pass;
        for(int rate:{44100,48000}){
            e=std::make_unique<RealtimeEngine>();e->prepare(float(rate),settings());Controls controls;controls.pitch=-12.;controls.formant=-3.;e->reset(controls);warm(*e,rate,controls);
            auto& g=e->generations_[std::size_t(e->current_)];unsigned matchedActual=0,nonunityActual=0;
            const std::array<std::array<double,2>,6> pairs{{{{.5,.5}},{{1.,1.}},{{2.,2.}},{{.5,std::pow(2.,-.25)}},{{1.,.5}},{{1.,2.}}}};
            for(const auto pair:pairs){
                const auto beforeSource0=g.channel[0].source,beforeSource1=g.channel[1].source;
                const auto phase=g.phaseOffset,targetPhase=g.targetPhaseOffset;const auto id=g.id,capture=g.captureSample;
                const bool tuned=e->tuneTarget(g,pair[0],pair[1]);const auto p=g.targetAcPower58;
                bool ok=tuned&&g.phaseOffset==phase&&g.targetPhaseOffset==targetPhase&&g.id==id&&g.captureSample==capture
                    &&std::memcmp(beforeSource0.data(),g.channel[0].source.data(),std::size_t(g.tableSize)*sizeof(float))==0
                    &&std::memcmp(beforeSource1.data(),g.channel[1].source.data(),std::size_t(g.tableSize)*sizeof(float))==0;
                double acEnergy=0.,dcError=0.,c1Relative=0.;
                for(const auto& channel:g.channel){double mean=0.,energy=0.;std::complex<double> c1{};
                    for(int i=0;i<g.tableSize;++i){const double x=channel.target[std::size_t(i)];mean+=x;
                        c1+=x*std::polar(1.,-tau56*double(i)/g.tableSize);}
                    mean/=g.tableSize;
                    for(int i=0;i<g.tableSize;++i){const double x=double(channel.target[std::size_t(i)])-mean;energy+=x*x;}
                    acEnergy+=energy/g.tableSize;dcError=std::max(dcError,std::abs(mean-channel.spectrum[0].real()/2048.));
                    const std::size_t c=&channel==&g.channel[0]?0:1;
                    const auto metadata=g.targetC1.coefficient[c]/2048.;
                    c1Relative=std::max(c1Relative,std::abs(c1/double(g.tableSize)-metadata)/std::max(1.e-12,std::abs(metadata)));
                }
                const double expected=p.sourceSupportedAc/(2048.*2048.);
                const bool energyQualified=p.reason==R::matched;
                const double relative=energyQualified?std::abs(acEnergy-expected)/std::max(expected,1.e-30):0.;
                ok=ok&&dcError<=32.*std::numeric_limits<float>::epsilon()&&c1Relative<=32.*std::numeric_limits<float>::epsilon()
                    &&relative<=32.*std::numeric_limits<float>::epsilon();
                if(energyQualified){++matchedActual;if(p.appliedScale!=1.)++nonunityActual;}
                if(pair[0]==pair[1])ok=ok&&p.reason==R::proportional&&p.appliedScale==1.&&!p.measured;
                else ok=ok&&p.measured&&((p.qualified&&p.reason==R::matched)
                    ||(!p.qualified&&p.appliedScale==1.&&p.reason!=R::disabled&&p.reason!=R::proportional&&p.reason!=R::quiet));
                if(count++)out<<',';out<<"{\"id\":\"actual-tune\",\"rate\":"<<rate<<",\"P\":"<<pair[0]<<",\"F\":"<<pair[1]
                    <<",\"passed\":"<<(ok?"true":"false")<<",\"reason\":"<<int(p.reason)<<",\"scale\":"<<p.appliedScale
                    <<",\"N\":"<<g.tableSize<<",\"source_support_ac\":"<<p.sourceSupportedAc<<",\"target_support_ac\":"<<p.targetSupportedAc
                    <<",\"source_full_ac\":"<<p.sourceFullAc<<",\"source_removed_ac\":"<<p.sourceRemovedAc
                    <<",\"table_ac_energy_qualified\":"<<(energyQualified?"true":"false")<<",\"table_ac_relative_error\":";
                if(energyQualified)out<<relative;else out<<"null";
                out<<",\"table_dc_absolute_error\":"<<dcError
                    <<",\"target_c1_relative_error\":"<<c1Relative<<'}';pass=ok&&pass;
            }
            const auto old0=g.channel[0].target,old1=g.channel[1].target;const auto c1=g.targetC1;const auto metadata=g.targetAcPower58;
            const bool exercised=matchedActual>0&&nonunityActual>0;
            if(count++)out<<',';out<<"{\"id\":\"actual-nonunity-energy-coverage\",\"rate\":"<<rate<<",\"passed\":"<<(exercised?"true":"false")
                <<",\"actual_matched\":"<<matchedActual<<",\"actual_matched_nonunity\":"<<nonunityActual<<'}';pass=exercised&&pass;
            const auto counts=e->targetAcPowerReasonCounts58_;const auto sample=g.targetSample;const auto oldPitch=g.pitchRatio,oldFormant=g.formantRatio;
            // DC is finite and absent from the AC-power prepass. This passes
            // that prepass and stages channel0, then channel1 fails the actual
            // existing inverse-table >64 validation before either commits.
            const auto source=g.channel[1].spectrum[0];g.channel[1].spectrum[0]={2048.*65.,0.};
            const bool failed=!e->tuneTarget(g,.5,1.4);g.channel[1].spectrum[0]=source;
            const bool transaction=failed&&std::memcmp(old0.data(),g.channel[0].target.data(),std::size_t(g.tableSize)*sizeof(float))==0
                &&std::memcmp(old1.data(),g.channel[1].target.data(),std::size_t(g.tableSize)*sizeof(float))==0
                &&g.targetSample==sample&&g.targetC1.coefficient==c1.coefficient&&g.targetC1.peakMagnitude==c1.peakMagnitude
                &&g.pitchRatio==oldPitch&&g.formantRatio==oldFormant
                &&g.targetAcPower58.reason==metadata.reason&&g.targetAcPower58.appliedScale==metadata.appliedScale
                &&g.targetAcPower58.requestedScale==metadata.requestedScale&&g.targetAcPower58.qualified==metadata.qualified
                &&g.targetAcPower58.measured==metadata.measured&&g.targetAcPower58.sourceSupportedAc==metadata.sourceSupportedAc
                &&g.targetAcPower58.targetSupportedAc==metadata.targetSupportedAc&&g.targetAcPower58.sourceFullAc==metadata.sourceFullAc
                &&g.targetAcPower58.sourceRemovedAc==metadata.sourceRemovedAc
                &&e->targetAcPowerReasonCounts58_==counts;
            if(count++)out<<',';out<<"{\"id\":\"second-channel-transaction\",\"rate\":"<<rate<<",\"passed\":"<<(transaction?"true":"false")<<'}';pass=transaction&&pass;
        }
        out<<"],\"case_count\":"<<count<<",\"passed\":"<<(pass?"true":"false")<<"}";allPassed=pass&&allPassed;return out.str();
    }
#endif
'''


def build(original):
    text=original.replace('#include <LowLatencyVoiceEngine.h>',
        '#include <LowLatencyVoiceEngine.h>\n#include "VoxShiftRenderer.h"\n#include <iomanip>\n#include <sstream>\n#include <limits>\n'
        '#if !defined(VOXSHIFT_TARGET_POWER58_CANDIDATE) || !defined(VOXSHIFT_TARGET_POWER58_ON) || !defined(VOXSHIFT_TARGET_POWER58_FIXED_TRANSFORM)\n#error Explicit58role_required\n#endif',1)
    marker='    static RealtimeSettings settings(bool legacy=false){\n'
    if text.count(marker)!=1:raise ValueError('Unique existing settings factory required')
    text=text.replace(marker,marker+'''        if(!legacy){auto actual=voxshift_detail::rollingSettings();
            need56(!actual.stabilizeTargetPhase&&!actual.scaleSourcePhaseResiduals,"Declared phasefalse/false required");
            if(VOXSHIFT_TARGET_POWER58_FIXED_TRANSFORM)actual.cycleTransformMode=CycleTransformMode::fixed2048;
#if VOXSHIFT_TARGET_POWER58_CANDIDATE
            actual.targetAcPower58=VOXSHIFT_TARGET_POWER58_ON?TargetAcPowerPolicy58::matchedCarrierStereoMax2:TargetAcPowerPolicy58::preserveExisting;
#endif
            return actual;}
''',1)
    marker='struct RealtimeEngineTestAccess {\n'
    if text.count(marker)!=1:raise ValueError('Unique existing friend required')
    text=text.replace(marker,marker+METHOD,1)
    marker='        std::printf("],\\"case_count\\":%u'
    if text.count(marker)!=1:raise ValueError('Unique original summary required')
    text=text.replace(marker,'''        std::string power58Json="null";
#if VOXSHIFT_TARGET_POWER58_CANDIDATE && VOXSHIFT_TARGET_POWER58_ON
        power58Json=vox::RealtimeEngineTestAccess::targetPower58(passed);
#endif
'''+marker,1)
    text=text.replace(',\\"reported_delay_unchanged\\":true',',\\"target_power58\\":%s,\\"reported_delay_unchanged\\":true',1)
    marker='count,passed?"true":"false");'
    if text.count(marker)!=1:raise ValueError('Unique original summary args required')
    text=text.replace(marker,'count,passed?"true":"false",power58Json.c_str());',1)
    return text
