// VoxShift ARM synthetic functional probe; no host, device audio or timers.
// The setup marker is replaced with the frozen native adapter's whitelist output.
// argv: rate sourceHz pitchSt formantSt kind block inPlace
// stdout rows: inputL,inputR,outputL,outputR, little-endian float32.
// stderr: one detached JSON object; startup/tail remain in the raw stream.
#include "LowLatencyVoiceEngine.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <vector>

namespace {
constexpr double Tau=6.283185307179586476925286766559;
using Frame=std::array<float,2>;
using Row=std::array<float,4>;

// VoxShift fixture's three spectral-envelope peaks, not a runtime DSP helper.
double envelope(double frequency){
    const auto gaussian=[](double x){return std::exp(-.5*x*x);};
    return .03*std::exp(-frequency/9000.)+gaussian((frequency-800.)/180.)
        +.7*gaussian((frequency-1600.)/240.)+.5*gaussian((frequency-3200.)/360.);
}
std::vector<Frame> fixture(int rate,double hz,const std::string& kind){
    const int frames=int(std::lround(.7*rate));
    const int count=int(std::floor(.45*rate/hz));
    std::vector<double> weights(std::size_t(count),0.);
    double squares=0.;
    for(int h=1;h<=count;++h){const double w=envelope(h*hz);weights[std::size_t(h-1)]=w;squares+=w*w;}
    const double inputGain=std::pow(10.,-18./20.)/std::sqrt(.5*squares);
    std::vector<Frame> result(std::size_t(frames),Frame{});
    for(int n=0;n<frames;++n){
        const double t=double(n)/rate;
        if(t<.1||t>=.6)continue;
        double value=0.;
        for(int h=1;h<=count;++h)value+=weights[std::size_t(h-1)]*std::cos(Tau*hz*h*t);
        const double fade=std::min({1.,(t-.1)/.005,(.6-t)/.005});
        const float left=float(value*inputGain*std::max(0.,fade));
        const float right=kind=="antiphase"?-left:kind=="one-sided"?0.f:.7f*left;
        result[std::size_t(n)]={left,right};
    }
    return result;
}
}

int main(int argc,char** argv){
    if(argc!=8)return 2;
    const int rate=std::atoi(argv[1]);const double hz=std::strtod(argv[2],nullptr);
    vox::Controls controls;controls.pitch=std::strtof(argv[3],nullptr);controls.formant=std::strtof(argv[4],nullptr);
    const std::string kind=argv[5];const int block=std::atoi(argv[6]);const bool inPlace=std::atoi(argv[7])!=0;
    if(rate<8000||rate>192000||hz<65||hz>1000||block<1||!std::isfinite(hz)
        ||!std::isfinite(controls.pitch)||!std::isfinite(controls.formant)
        ||std::abs(controls.pitch)>12.f||std::abs(controls.formant)>12.f)return 3;
    controls.mix=1.f;controls.gain=1.f;controls.drive=0.f;controls.mode=0;controls.link=false;controls.bypass=false;
    if(kind=="neutral")controls.pitch=controls.formant=0.f;
    else if(kind=="bypass")controls.bypass=true;
    else if(kind=="dry")controls.mix=0.f;
    else if(kind=="quantize")controls.mode=1;
    else if(kind=="robot")controls.mode=2;
    else if(kind=="linked"){controls.link=true;controls.formant=0.f;}
    else if(kind!="shift"&&kind!="antiphase"&&kind!="one-sided"&&kind!="reset")return 4;
    auto state=std::make_unique<vox::RealtimeEngine>();auto& engine=*state;
    vox::RealtimeSettings realtimeSettings;
        realtimeSettings.maxCaptureIntervalMs=1.0;
        realtimeSettings.modelGainTimeSeconds=0.00035;
        realtimeSettings.minimumPitchWindowPeriods=1.0;
        realtimeSettings.maximumFormantSemitones=24.0;
        realtimeSettings.initializePitchFromFirstEstimate=true;
        realtimeSettings.invalidateModelOnUnvoiced=true;
        realtimeSettings.stabilizeTargetPhase=false;
        realtimeSettings.scaleSourcePhaseResiduals=false;
        realtimeSettings.adaptivePitchAnalysis=true;
        realtimeSettings.allowProvisionalPitch=true;
        realtimeSettings.preferStableYinOnCrossingConflict=true;
        realtimeSettings.envelopeProfile=vox::CycleEnvelopeProfile::sourceLineNaturalCubic;
        realtimeSettings.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;
        realtimeSettings.cycleTransformMode=vox::CycleTransformMode::adaptiveSourceOversampled;
        engine.prepare(float(rate),realtimeSettings);
    engine.reset(controls);
    const auto input=fixture(rate,hz,kind);
    std::vector<Row> output(input.size(),Row{});
    std::uint64_t modelFailures=0,futureReads=0,staleReads=0,filterFailures=0,conflictOverrides=0;
    std::uint64_t firstModel=0,voicedFrames=0,wrongWarmSourceFrames=0;
    double sourceHzAtBodyEnd=0,maximumPeak=0,wetError=0,outputStemError=0;
    bool allFinite=true,exactDry=true,rightZero=true,antiExact=true;
    auto process=[&](bool record){
        bool equal=true;
        for(std::size_t start=0;start<input.size();start+=std::size_t(block)){
            for(std::size_t n=start;n<std::min(input.size(),start+std::size_t(block));++n){
                float left=input[n][0],right=input[n][1],outLeft=0,outRight=0;
                if(inPlace){engine.tick(left,right,left,right,controls);outLeft=left;outRight=right;}
                else engine.tick(left,right,outLeft,outRight,controls);
                const Row row={input[n][0],input[n][1],outLeft,outRight};
                if(!record){equal=equal&&std::memcmp(output[n].data(),row.data(),sizeof(Row))==0;continue;}
                output[n]=row;const auto d=engine.observation();const auto stems=engine.stems();
                modelFailures=std::max(modelFailures,d.modelFailures);futureReads=std::max(futureReads,d.futureReadAttempts);
                staleReads=std::max(staleReads,d.staleReadAttempts);filterFailures=std::max(filterFailures,d.filterFailures);
                conflictOverrides=std::max(conflictOverrides,d.pitchConflictOverrides);
                if(d.modelValid&&!firstModel)firstModel=n+1;
                if(d.voiced)++voicedFrames;
                if(n>=std::size_t(std::lround(.25*rate))&&n<std::size_t(std::lround(.55*rate))&&d.voiced){
                    const double error=1200.*std::log2(d.sourceHz/hz);
                    if(!std::isfinite(error)||std::abs(error)>25.)++wrongWarmSourceFrames;
                }
                if(n==std::size_t(std::lround(.55*rate)))sourceHzAtBodyEnd=d.sourceHz;
                allFinite=allFinite&&std::isfinite(outLeft)&&std::isfinite(outRight);
                exactDry=exactDry&&outLeft==input[n][0]&&outRight==input[n][1];
                rightZero=rightZero&&outRight==0.f;antiExact=antiExact&&outRight==-outLeft;
                maximumPeak=std::max(maximumPeak,double(std::max(std::abs(outLeft),std::abs(outRight))));
                wetError=std::max(wetError,double(std::max(std::abs((stems.periodicL+stems.innovationL)-stems.wetL),std::abs((stems.periodicR+stems.innovationR)-stems.wetR))));
                outputStemError=std::max(outputStemError,double(std::max(std::abs(stems.outputL-outLeft),std::abs(stems.outputR-outRight))));
            }
        }
        return equal;
    };
    process(true);bool resetExact=true;
    if(kind=="reset"){engine.reset(controls);resetExact=process(false);}
    const auto settings=engine.settings();const auto d=engine.observation();
    const bool dryRequired=kind=="neutral"||kind=="dry"||kind=="bypass";
    const bool settingsExact=settings.maxCaptureIntervalMs==1.&&settings.modelGainTimeSeconds==.00035
        &&settings.minimumPitchWindowPeriods==1.&&settings.maximumFormantSemitones==24.
        &&settings.initializePitchFromFirstEstimate&&settings.invalidateModelOnUnvoiced
        &&settings.adaptivePitchAnalysis&&settings.allowProvisionalPitch
        &&settings.analysisReference==vox::VoiceAnalysisReferencePolicy::stableEnergyChannel
        &&settings.envelopeProfile==vox::CycleEnvelopeProfile::sourceLineNaturalCubic
        &&settings.cycleTransformMode==vox::CycleTransformMode::adaptiveSourceOversampled
        &&settings.preferStableYinOnCrossingConflict&&!settings.stabilizeTargetPhase&&!settings.scaleSourcePhaseResiduals;
    const bool passed=allFinite&&engine.latencySamples()==0&&settingsExact&&modelFailures==0&&futureReads==0&&staleReads==0&&filterFailures==0
        &&wetError<=4.*1.1920928955078125e-7&&outputStemError==0&&resetExact&&wrongWarmSourceFrames==0
        &&firstModel>0&&(!dryRequired||exactDry)
        &&(kind!="one-sided"||rightZero)&&(kind!="antiphase"||antiExact);
    std::fprintf(stderr,"{\"schema\":\"voxshift-arm-functional-probe-v1\",\"passed\":%s,\"rate\":%d,\"source_hz\":%.17g,\"pitch_st\":%.9g,\"formant_st\":%.9g,\"kind\":\"%s\",\"block\":%d,\"in_place\":%s,\"frames\":%zu,\"pointer_bits\":%zu,\"engine_bytes\":%zu,\"latency_samples\":%d,\"settings_exact\":%s,\"all_finite\":%s,\"exact_dry\":%s,\"reset_exact\":%s,\"one_sided_right_zero\":%s,\"antiphase_exact\":%s,\"model_failures\":%llu,\"future_reads\":%llu,\"stale_reads\":%llu,\"filter_failures\":%llu,\"conflict_overrides\":%llu,\"first_model_sample\":%llu,\"voiced_frames\":%llu,\"warm_source_pitch_errors\":%llu,\"source_hz_at_body_end\":%.17g,\"pitch_ratio\":%.17g,\"formant_ratio\":%.17g,\"raw_peak\":%.17g,\"wet_reconstruction_error\":%.17g,\"output_stem_error\":%.17g}\n",
        passed?"true":"false",rate,hz,double(controls.pitch),double(controls.formant),kind.c_str(),block,inPlace?"true":"false",output.size(),sizeof(void*)*8,sizeof(vox::RealtimeEngine),engine.latencySamples(),settingsExact?"true":"false",allFinite?"true":"false",exactDry?"true":"false",resetExact?"true":"false",rightZero?"true":"false",antiExact?"true":"false",
        static_cast<unsigned long long>(modelFailures),static_cast<unsigned long long>(futureReads),static_cast<unsigned long long>(staleReads),static_cast<unsigned long long>(filterFailures),static_cast<unsigned long long>(conflictOverrides),static_cast<unsigned long long>(firstModel),static_cast<unsigned long long>(voicedFrames),static_cast<unsigned long long>(wrongWarmSourceFrames),sourceHzAtBodyEnd,d.pitchRatio,d.formantRatio,maximumPeak,wetError,outputStemError);
    if(std::fwrite(output.data(),sizeof(Row),output.size(),stdout)!=output.size())return 5;
    return passed?0:6;
}
