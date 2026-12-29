// Compact synthetic friend probe. Existing policy owns all phase math.
#include "VoxShiftRenderer.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>

namespace {
void require61(bool value,const char* why){if(!value)throw std::runtime_error(why);}
constexpr double tau61=6.283185307179586476925286766559;
float input61(std::size_t frame){const double p=tau61*220.*double(frame)/44100.;return float(.12*std::sin(p)+.04*std::sin(2*p)+.02*std::sin(3*p));}
bool equal61(double a,double b){return std::memcmp(&a,&b,sizeof(double))==0;}
double distance61(double a,double b){return std::abs(std::remainder(a-b,1.));}
void write61(std::ofstream& out,const void* p,std::size_t n){out.write(static_cast<const char*>(p),std::streamsize(n));require61(bool(out),"Owned probe write failed");}
}
namespace vox {
struct RealtimeEngineTestAccess {
    using Policy=CyclePhasePolicy;
    static bool safe(const RealtimeEngine& e){const auto o=e.observation();return !o.modelFailures&&!o.filterFailures&&!o.futureReadAttempts&&!o.staleReadAttempts;}
    static void warm(RealtimeEngine& e,const Controls& controls){
        for(std::size_t n=0;n<3969;++n){float a,b;const float x=input61(n);e.tick(x,.7f*x,a,b,controls);require61(std::isfinite(a)&&std::isfinite(b),"Nonfinite warm output");}
        require61(safe(e)&&e.cycleValid_&&e.pitchVoiced_&&e.voicedWeight_>.99&&e.generations_[e.current_].valid&&e.generations_[1-e.current_].valid,"Actual current rolling fixture did not acquire");
    }
    static void invariant(std::ofstream& out,RealtimeEngine& e){
        const auto& a=e.channels_[0];const auto& b=e.channels_[1];
        const double weight=std::min(1.,double(e.blendPosition_)/e.blendLength_);
        const auto source=[&](int ch){const auto& n=e.generations_[e.current_];const auto& o=e.generations_[e.previous_];const double ns=e.tableSample(n,ch,e.inputPhase_,false),os=e.tableSample(o,ch,e.inputPhase_,false);return os+(ns-os)*weight;};
        const std::array<double,33> row{{double(e.clock_),e.hz_,e.inputPhase_,e.outputPhase_,double(e.pitchVoiced_),double(e.cycleValid_),e.voicedWeight_,
            double(e.current_),double(e.previous_),double(e.blendPosition_),double(e.blendLength_),double(e.lastCapture_),double(e.lastRetune_),double(e.nextGeneration_),
            a.correlation,a.reference,a.modelGain,b.correlation,b.reference,b.modelGain,source(0),source(1),
            double(e.stems_.dryL),double(e.stems_.dryR),double(e.stems_.innovationL),double(e.stems_.innovationR),
            e.pitch_,e.formant_,e.drive_,e.mix_,e.gain_,e.bypass_,double(e.pitchInitialized_)}};
        write61(out,row.data(),sizeof(row));
    }
    static void tables(std::ofstream& out,const RealtimeEngine& e){
        for(const auto& g:e.generations_){
            const std::array<double,10> header{{double(g.valid),double(g.id),double(g.tableSize),g.period,g.start,g.phaseOffset,double(g.captureSample),double(g.targetSample),g.pitchRatio,g.formantRatio}};
            write61(out,header.data(),sizeof(header));
            for(const auto& ch:g.channel){write61(out,ch.source.data(),std::size_t(g.tableSize)*sizeof(float));write61(out,ch.target.data(),std::size_t(g.tableSize)*sizeof(float));}
        }
    }
    static bool case61(const std::string& directory,const std::string& label,int kind){
        auto e=std::make_unique<RealtimeEngine>();const auto settings=voxshift_detail::rollingSettings();
        require61(!settings.stabilizeTargetPhase&&!settings.scaleSourcePhaseResiduals&&settings.modelGainTimeSeconds==.00035,"Actual current settings required");
        e->prepare(44100.f,settings);Controls controls;controls.pitch=-12;controls.formant=-3;e->reset(controls);warm(*e,controls);
        e->previous_=1-e->current_;e->blendPosition_=4;e->blendLength_=16;
        e->generations_[e->previous_].targetPhaseOffset=.11;e->generations_[e->current_].targetPhaseOffset=.39;
        const bool full=kind==0;const bool partial=kind==1||kind==2||kind==4;
        e->cycleValid_=!full&&!partial;e->voicedWeight_=full?0.:(kind==2?1.e-12:(partial?.5:1.));
        if(kind==4)e->previous_=e->current_;
        if(kind==5)for(auto& g:e->generations_)for(auto& c:g.targetC1.coefficient)c={};
        if(kind==6)for(auto& g:e->generations_)g.targetC1.coefficient[1]*=-1.;
        if(kind==7)for(auto& g:e->generations_)g.valid=false;
        if(kind==8)e->hz_=880.;
        // Arrange the capture point AFTER this tick's common carrier advance.
        e->inputPhase_=RealtimeEngine::wrapPhase(e->inputPhase_+e->hz_/44100.);
        e->outputPhase_=RealtimeEngine::wrapPhase(e->outputPhase_+.5*e->hz_/44100.);
        const auto oldCurrent=e->current_;const int oldN=e->generations_[oldCurrent].tableSize;
        const auto oldClock=e->clock_;const auto oldWeight=e->voicedWeight_;
        const auto oldPrevious=e->previous_;const auto& old=e->generations_[oldPrevious];const auto& now=e->generations_[oldCurrent];
        const double nextWeight=e->blendWeight(),previousWeight=std::min(1.,double(e->blendPosition_)/e->blendLength_);
        Policy::StereoC1 reference{},wrong{};
        const bool available=oldWeight>0.&&Policy::audible({old.targetC1,old.targetPhaseOffset,old.valid},{now.targetC1,now.targetPhaseOffset,now.valid},nextWeight,reference);
        const bool wrongAvailable=oldWeight>0.&&Policy::audible({old.targetC1,old.targetPhaseOffset,old.valid},{now.targetC1,now.targetPhaseOffset,now.valid},previousWeight,wrong);
        std::ofstream protect(directory+"/"+label+".protected",std::ios::binary),data(directory+"/"+label+".tables",std::ios::binary);
        invariant(protect,*e);tables(data,*e);
        const bool captured=e->captureCycle(.5,std::exp2(-3./12.));require61(captured&&safe(*e),"Actual controlled capture failed");
        const auto& fresh=e->generations_[e->current_];const double offset=fresh.targetPhaseOffset;const int newN=fresh.tableSize;
        bool pass=e->clock_==oldClock&&equal61(e->voicedWeight_,oldWeight)&&e->cycleValid_&&e->latencySamples()==0;
        pass=pass&&(full?e->previous_==e->current_:e->previous_==oldCurrent);
        if(kind==8)pass=pass&&fresh.tableSize!=oldN;
        bool readOnce=true;
        for(int ch=0;ch<2;++ch)for(double phase:{0.,.17,.49,.91}){
            double expected=0.;
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
            const double usedOffset=fresh.targetPhaseOffset;
#else
            const double usedOffset=fresh.phaseOffset;
#endif
            readOnce=readOnce&&e->selectedReader().readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,dsp_lab::runtime::SincMixedBackend::neon4>(
                fresh.channel[ch].target.data(),std::size_t(fresh.tableSize),RealtimeEngine::wrapPhase(phase+usedOffset)*fresh.tableSize,expected)
                &&equal61(expected,e->tableSample(fresh,ch,phase,true));
        }
        pass=pass&&readOnce;
        bool qualified=false,referenceExact=true,wrongDistinguished=false,resetClear=true;int status=-1;
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        const auto observed=e->birthC1Phase61_;
        pass=pass&&observed.attempted&&observed.accepted&&observed.generation==fresh.id&&observed.sample==oldClock
            &&observed.fullyReleased==full&&observed.partialRelease==partial&&equal61(observed.priorVoicedWeight,oldWeight)
            &&observed.referenceExamined&&observed.referenceRequested==(oldWeight>0.)&&observed.referenceAvailable==available
            &&equal61(observed.referenceWeight,nextWeight)&&observed.alignmentAttempted==available;
        if(available){
            for(int c=0;c<2;++c)referenceExact=referenceExact&&observed.reference.coefficient[c]==reference.coefficient[c]&&equal61(observed.reference.peakMagnitude[c],reference.peakMagnitude[c]);
            const auto expected=Policy::align(reference,fresh.targetC1);qualified=expected.qualified();status=int(expected.status);
            pass=pass&&observed.alignment.status==expected.status&&referenceExact;
            if(qualified)pass=pass&&distance61(offset,expected.targetOffset)<2.e-14;
            else pass=pass&&equal61(offset,fresh.phaseOffset);
            if(wrongAvailable)wrongDistinguished=std::abs(wrong.coefficient[0]-reference.coefficient[0])>1.e-8;
        }else pass=pass&&!observed.alignmentAttempted&&equal61(offset,fresh.phaseOffset);
        if(kind==1||kind==2||kind==3)pass=pass&&qualified&&distance61(offset,0.)>1.e-8&&wrongDistinguished;
        if(kind==5||kind==6)pass=pass&&!qualified&&observed.alignmentAttempted;
        if(kind==7)pass=pass&&!observed.referenceAvailable&&!observed.alignmentAttempted;
#endif
        invariant(protect,*e);tables(data,*e);
        // Stored-source retune must preserve the accepted target origin.
        e->lastRetune_=e->clock_-RealtimeEngine::RetuneCadence;e->retuneChangedTables(.75,.9);
        const bool retunePreserved=safe(*e)&&equal61(e->generations_[e->current_].targetPhaseOffset,offset);pass=pass&&retunePreserved;
        invariant(protect,*e);tables(data,*e);
        // Actual post-boundary rendering observes source/gain/innovation again.
        for(unsigned n=0;n<64;++n){float a,b;const float x=input61(3969+n);e->tick(x,.7f*x,a,b,controls);pass=pass&&std::isfinite(a)&&std::isfinite(b)&&safe(*e);invariant(protect,*e);}
        e->reset(controls);
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        resetClear=!e->birthC1Phase61_.attempted&&!e->birthC1Phase61_.accepted&&!e->birthC1Phase61_.alignmentAttempted;
#endif
        pass=pass&&resetClear;protect.close();data.close();require61(bool(protect)&&bool(data),"Probe close failed");
        std::cout<<"{\"id\":\""<<label<<"\",\"passed\":"<<pass<<",\"captured\":"<<captured
            <<",\"full_release\":"<<full<<",\"partial_release\":"<<partial<<",\"old_N\":"<<oldN<<",\"new_N\":"<<newN
            <<",\"reference_available\":"<<available<<",\"reference_exact\":"<<referenceExact<<",\"qualified\":"<<qualified
            <<",\"status_if_attempted\":"<<status<<",\"would_be_weight\":"<<nextWeight<<",\"previous_weight\":"<<previousWeight
            <<",\"negative_weight_distinguished\":"<<wrongDistinguished<<",\"target_offset\":"<<offset<<",\"target_read_offset_once\":"<<readOnce
            <<",\"retune_preserved_offset\":"<<retunePreserved<<",\"reset_clear\":"<<resetClear<<"}";
        return pass;
    }
    static bool failed(){
        auto e=std::make_unique<RealtimeEngine>();e->prepare(44100.f,voxshift_detail::rollingSettings());Controls c;e->reset(c);
        const auto clock=e->clock_,generation=e->nextGeneration_;const bool result=e->captureCycle(.5,.84);
        bool pass=!result&&e->clock_==clock&&e->nextGeneration_==generation&&safe(*e);
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        const auto& o=e->birthC1Phase61_;pass=pass&&o.attempted&&!o.accepted&&!o.referenceExamined&&!o.alignmentAttempted&&o.generation==0;
#endif
        std::cout<<"{\"id\":\"cold_failed_capture\",\"passed\":"<<pass<<",\"captured\":"<<result<<"}";return pass;
    }
};
}
int main(int argc,char** argv){
    try{require61(argc==2,"Owned output directory required");std::cout<<std::boolalpha<<std::setprecision(17);bool pass=true;
        std::cout<<"{\"schema\":\"voxshift-birth61-compact-control-v1\",\"cases\":[";
        const char* names[]={"full_release","partial_half","partial_tiny","ordinary","alias","weak","stereo_conflict","invalid_reference","unequal_N"};
        for(int n=0;n<9;++n){if(n)std::cout<<',';pass=vox::RealtimeEngineTestAccess::case61(argv[1],names[n],n)&&pass;}
        std::cout<<',';pass=vox::RealtimeEngineTestAccess::failed()&&pass;
        // Lifecycle contrast: 31/32 is already complete on the would-be tick.
        const double A=-.4,B=.7,w=5./16.;const double error=B-((1-w)*A+w*B);
        const bool lifecycle=std::abs(error-(1-w)*(B-A))<1.e-14&&std::min(1.,double(31+1)/32)==1.;pass=pass&&lifecycle;
        std::cout<<"],\"lifecycle_negative_control\":"<<lifecycle<<",\"lifecycle_error\":"<<error<<",\"passed\":"<<pass<<"}\n";return pass?0:1;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
