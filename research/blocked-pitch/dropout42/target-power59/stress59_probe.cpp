// SPDX-License-Identifier: MIT
// VoxShift controlled-source observer. DSP Lab owns process/Float transport,
// workspaces and file identities; this adapter owns the actual engine/profile.
#define VOXSHIFT_TARGET_POWER58_OBSERVER_API 1
#define VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION 1
#include <LowLatencyVoiceEngine.h>
#include "VoxShiftRenderer.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#include <tuple>
#include <limits>
#ifndef VOXSHIFT_TARGET_POWER59_SELECTOR
#error Explicit_power59_selector_required
#endif
#if !defined(VOXSHIFT_TARGET_POWER58_CANDIDATE) || !defined(VOXSHIFT_TARGET_POWER58_ON) || !defined(VOXSHIFT_TARGET_POWER58_FIXED_TRANSFORM)
#error Explicit_broad58_role_and_supported_setup_required
#endif

namespace vox {
struct RealtimeEngineTestAccess {
#include "power59_observer.inc"
    static void require(bool value,const char* message){if(!value)throw std::runtime_error(message);}
    static void capture(const std::string& prefix,int rate,std::size_t frames,float pitch,float formant){
        std::vector<float> input(2*frames),output(2*frames);
        require(std::fread(input.data(),sizeof(float),input.size(),stdin)==input.size(),"Complete supplied stereo Float32 input required");
        require(std::fgetc(stdin)==EOF,"Unexpected input suffix");
        auto engine=std::make_unique<RealtimeEngine>();auto s=voxshift_detail::rollingSettings();
        require(!s.stabilizeTargetPhase&&!s.scaleSourcePhaseResiduals,"Current phasefalse/false required");
        if(VOXSHIFT_TARGET_POWER58_FIXED_TRANSFORM)s.cycleTransformMode=CycleTransformMode::fixed2048;
#if VOXSHIFT_TARGET_POWER58_CANDIDATE
#if VOXSHIFT_TARGET_POWER59_SELECTOR == 2
        s.targetAcPower58=TargetAcPowerPolicy58::boundedCarrierStereoMax2;
#else
        s.targetAcPower58=static_cast<TargetAcPowerPolicy58>(VOXSHIFT_TARGET_POWER59_SELECTOR);
#endif
        require(int(s.targetAcPower58)==VOXSHIFT_TARGET_POWER59_SELECTOR,"Explicit supplied selector required");
#endif
        engine->prepare(float(rate),s);
        require(int(engine->settings_.targetAcPower58)==VOXSHIFT_TARGET_POWER59_SELECTOR,"Prepared selector changed");
        Controls controls;controls.pitch=pitch;controls.formant=formant;
        controls.gain=1.f;controls.drive=0.f;controls.mix=1.f;controls.link=false;controls.mode=0;controls.bypass=false;engine->reset(controls);
        std::ofstream trace(prefix+".trace",std::ios::binary),sources(prefix+".sources",std::ios::binary),births(prefix+".births",std::ios::binary);
        std::ofstream power(prefix+".power59",std::ios::binary);
        require(bool(trace)&&bool(sources)&&bool(births)&&bool(power),"Owned observer files required");
        std::uint64_t lastBirth=0,birthCount=0;std::size_t firstEligible=frames,firstCorrection=frames,modelled=0;
        for(std::size_t block=0;block<frames;block+=128)for(std::size_t i=block;i<std::min(frames,block+128);++i){
            require(std::isfinite(input[2*i])&&std::isfinite(input[2*i+1]),"Finite supplied samples required");
            engine->tick(input[2*i],input[2*i+1],output[2*i],output[2*i+1],controls);
            require(std::isfinite(output[2*i])&&std::isfinite(output[2*i+1]),"Nonfinite rendered output");
            const auto& e=*engine;const auto& g=e.generations_[std::size_t(e.current_)];const auto& a=e.channels_[0];const auto& b=e.channels_[1];
            const auto& st=e.stems_;const auto& ob=e.observation_;
            if(e.renderEligible_&&e.pitchVoiced_&&e.cycleValid_){++modelled;if(firstEligible==frames)firstEligible=i;}
            if(firstCorrection==frames&&(st.wetL!=input[2*i]||st.wetR!=input[2*i+1]))firstCorrection=i;
            // Prefix26 is protected, including actual innovation samples. The
            // remaining fields observe permitted target-dependent quantities.
            std::array<double,46> row{{double(e.clock_),e.hz_,e.confidence_,double(e.pitchVoiced_),double(e.cycleValid_),
                double(e.renderEligible_),double(e.renderConfirmed_),e.voicedWeight_,e.inputPhase_,e.outputPhase_,
                a.correlation,a.reference,a.modelGain,b.correlation,b.reference,b.modelGain,
                double(g.id),g.start,g.period,g.phaseOffset,double(g.captureSample),double(g.tableSize),
                double(e.blendPosition_),double(e.blendLength_),double(st.innovationL),double(st.innovationR),
                double(st.periodicL),double(st.periodicR),double(st.wetL),double(st.wetR),double(st.outputL),double(st.outputR),
                1.,0.,0.,0.,0.,0.,0.,0.,1.,double(ob.filterFailures),double(ob.modelFailures),double(ob.futureReadAttempts+ob.staleReadAttempts),
                double(g.targetSample),double(ob.targetTableUpdates)}};
#if VOXSHIFT_TARGET_POWER58_CANDIDATE
            const auto& p=g.targetAcPower58;
            row[32]=p.appliedScale;row[33]=double(p.reason);row[34]=double(p.measured);row[35]=double(p.qualified);
            row[36]=p.sourceSupportedAc;row[37]=p.targetSupportedAc;row[38]=p.sourceFullAc;row[39]=p.sourceRemovedAc;row[40]=p.requestedScale;
#endif
            trace.write(reinterpret_cast<const char*>(row.data()),sizeof(row));
            require(power59(power,e,i),"Version1 power40 sidecar failed");
            if(g.valid&&g.id!=lastBirth){
                lastBirth=g.id;++birthCount;const std::array<std::uint64_t,4> head{{std::uint64_t(i),g.id,std::uint64_t(g.tableSize),g.captureSample}};
                sources.write(reinterpret_cast<const char*>(head.data()),sizeof(head));
                for(const auto& channel:g.channel)sources.write(reinterpret_cast<const char*>(channel.source.data()),g.tableSize*sizeof(float));
                double tableAC=0.,maxDC=0.;
                for(const auto& channel:g.channel){double mean=0.;for(int j=0;j<g.tableSize;++j)mean+=channel.target[std::size_t(j)];mean/=g.tableSize;
                    double energy=0.;for(int j=0;j<g.tableSize;++j){const double x=double(channel.target[std::size_t(j)])-mean;energy+=x*x;}tableAC+=energy/g.tableSize;
                    maxDC=std::max(maxDC,std::abs(mean-channel.spectrum[0].real()/2048.));}
                const std::array<double,10> birth{{double(i),double(g.id),double(g.tableSize),row[32],row[33],row[34],row[35],row[36],tableAC,maxDC}};
                births.write(reinterpret_cast<const char*>(birth.data()),sizeof(birth));
            }
        }
        trace.close();sources.close();births.close();power.close();require(bool(trace)&&bool(sources)&&bool(births)&&bool(power),"Observer files did not close cleanly");
        const auto& ob=engine->observation_;std::ofstream meta(prefix+".json");
        meta<<std::setprecision(17)<<"{\"schema\":\"voxshift-broad58-actual-engine-v1\",\"rate\":"<<rate<<",\"frames\":"<<frames
            <<",\"block\":128,\"trace_columns\":46,\"protected_prefix_columns\":26,\"additional_protected_columns\":[44,45],\"birth_columns\":10,\"births\":"<<birthCount
            <<",\"latency_samples\":"<<engine->latencySamples()<<",\"first_eligible\":"<<firstEligible<<",\"first_correction\":"<<firstCorrection
            <<",\"modelled_frames\":"<<modelled<<",\"fixed2048\":"<<(VOXSHIFT_TARGET_POWER58_FIXED_TRANSFORM?"true":"false")
            <<",\"policy_on\":"<<(VOXSHIFT_TARGET_POWER58_ON?"true":"false")<<",\"model_failures\":"<<ob.modelFailures
            <<",\"filter_failures\":"<<ob.filterFailures<<",\"future_reads\":"<<ob.futureReadAttempts<<",\"stale_reads\":"<<ob.staleReadAttempts
            <<",\"power_sidecar_version\":1,\"power_sidecar_columns\":40,\"power_sidecar_reasons\":11,\"policy_selector\":"<<int(engine->settings_.targetAcPower58)
            <<",\"external_guidance\":false,\"CPU_measurement\":false}";meta.close();require(bool(meta),"Metadata close failed");
        require(std::fwrite(output.data(),sizeof(float),output.size(),stdout)==output.size(),"Complete output transport required");
    }
};
}
int main(int argc,char** argv){try{vox::RealtimeEngineTestAccess::require(argc==7,"prefix rate frames pitch formant role-token required");
    vox::RealtimeEngineTestAccess::capture(argv[1],std::stoi(argv[2]),std::stoull(argv[3]),std::stof(argv[4]),std::stof(argv[5]));return 0;
}catch(const std::exception& e){std::cerr<<"broad58: "<<e.what()<<'\n';return 2;}}
