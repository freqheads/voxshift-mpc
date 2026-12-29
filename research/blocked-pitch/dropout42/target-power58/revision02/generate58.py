"""Source-only optional masked stereo target-AC power policy; never builds.

The ordinary inverse route deliberately uses a coefficient-only prepass. No
extra spectrum buffer, callback allocation, DSP Lab copy or live source edit.
"""
from pathlib import Path
import difflib, hashlib, json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE_SHA='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'

API=r'''// Isolated candidate58: optional NEW target-level design, never default on.
// One scalar preserves the supported source-carrier AC spectral energy across
// both channels. This is not an output loudness or pulse-removal guarantee.
enum class TargetAcPowerPolicy58 { preserveExisting=0, matchedCarrierStereoMax2=1 };
enum class TargetAcPowerReason58 {
    disabled=0,proportional,quiet,matched,nonfinite,sourceZero,targetZero,
    subnormalEnergy,invalidRatio,boostBound,count
};
struct TargetAcPowerObservation58 {
    double sourceSupportedAc=0.,targetSupportedAc=0.,sourceFullAc=0.,sourceRemovedAc=0.;
    double requestedScale=1.,appliedScale=1.;
    TargetAcPowerReason58 reason=TargetAcPowerReason58::disabled;
    bool measured=false,qualified=false;
};
'''

HELPER=r'''    bool targetAcPowerRequested58(double P,double F)const noexcept{
        return settings_.targetAcPower58==TargetAcPowerPolicy58::matchedCarrierStereoMax2&&P!=F;
    }
    TargetAcPowerObservation58 finishTargetAcPower58(double P,double F,double sourceAc,
        double targetAc,double sourceFullAc)const noexcept{
        TargetAcPowerObservation58 result;
        if(settings_.targetAcPower58==TargetAcPowerPolicy58::preserveExisting)return result;
        if(P==F){result.reason=TargetAcPowerReason58::proportional;result.qualified=true;return result;}
        result.measured=true;result.sourceSupportedAc=sourceAc;result.targetSupportedAc=targetAc;
        result.sourceFullAc=sourceFullAc;result.sourceRemovedAc=sourceFullAc-sourceAc;
        if(!std::isfinite(sourceAc)||!std::isfinite(targetAc)||!std::isfinite(sourceFullAc)
            ||sourceAc<0.||targetAc<0.||sourceFullAc<0.){result.reason=TargetAcPowerReason58::nonfinite;return result;}
        if(sourceAc==0.&&targetAc==0.){result.reason=TargetAcPowerReason58::quiet;result.qualified=true;return result;}
        if(sourceAc==0.){result.reason=TargetAcPowerReason58::sourceZero;return result;}
        if(targetAc==0.){result.reason=TargetAcPowerReason58::targetZero;return result;}
        if(!std::isnormal(sourceAc)||!std::isnormal(targetAc)){
            result.reason=TargetAcPowerReason58::subnormalEnergy;return result;}
        const double ratio=sourceAc/targetAc;
        if(!std::isfinite(ratio)||!std::isnormal(ratio)||!(ratio>0.)){
            result.reason=TargetAcPowerReason58::invalidRatio;return result;}
        result.requestedScale=std::sqrt(ratio);
        if(!std::isfinite(result.requestedScale)||!(result.requestedScale>0.)){
            result.reason=TargetAcPowerReason58::invalidRatio;return result;}
        // Predeclared amplitude bound 2 (+6.020599913 dB), never audio-fitted.
        // Preserve alpha=1 on an unqualified case; this is NOT min(alpha,2).
        if(result.requestedScale>2.){result.reason=TargetAcPowerReason58::boostBound;return result;}
        result.appliedScale=result.requestedScale;result.reason=TargetAcPowerReason58::matched;
        result.qualified=true;return result;
    }
    static void applyTargetAcPower58(Complex* coefficients,int n,double scale)noexcept{
        if(scale==1.)return; // Preserve literal coefficients/metadata at unity.
        // DC remains byte-identical. A common real positive scalar retains
        // per-generation stereo ratios and phases in the mathematical design.
        for(int i=1;i<n;++i)coefficients[std::size_t(i)]*=scale;
    }
    bool measureOrdinaryTargetAcPower58(const Generation& generation,double P,double F,
        double& sourceAc,double& targetAc,double& sourceFullAc)const noexcept{
        // On-policy only. Same pure coefficient expressions/mask as the actual
        // ordinary target builder; repeats coefficient/log/exp work, not FFTs.
        for(int channel=0;channel<2;++channel){
            const auto& model=generation.channel[std::size_t(channel)];
            for(int i=1;i<generation.tableSize;++i)sourceFullAc+=std::norm(model.spectrum[std::size_t(i)]);
__COEFFICIENT_CORE__
                sourceAc+=2.*std::norm(model.spectrum[std::size_t(h)]);
                targetAc+=2.*std::norm(value);
            }
        }
        return true;
    }
'''


def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unique source58 site required: '+old[:100])
    return text.replace(old,new,1)


def build(source):
    if hashlib.sha256(source.encode()).hexdigest()!=BASE_SHA:raise ValueError('Exact integrated clean2cd required')
    packed_at=source.index('    bool tuneTargetPacked(')
    ordinary_at=source.index('    bool tuneTarget(Generation&')
    capture_at=source.index('    bool captureCycle(')
    packed=source[packed_at:ordinary_at];ordinary=source[ordinary_at:capture_at]
    loop='            for(int h=1;h<=generation.maximumHarmonic;++h){'
    final='                if(!std::isfinite(value.real())||!std::isfinite(value.imag()))return false;'
    def core(chunk):
        a=chunk.index(loop);b=chunk.index(final,a)+len(final)
        return chunk[a:b]
    coefficient_core=core(packed)
    if coefficient_core!=core(ordinary):raise ValueError('Packed/ordinary original coefficient policy must be literal-equal')
    helper=HELPER.replace('__COEFFICIENT_CORE__',coefficient_core)
    packed=once(packed,'        Complex* transformed=nullptr;',
        '        Complex* transformed=nullptr;\n        const bool measurePower58=targetAcPowerRequested58(P,F);\n        double sourceAc58=0.,targetAc58=0.,sourceFullAc58=0.;')
    packed=once(packed,'            auto& model=generation.channel[std::size_t(channel)];',
        '            auto& model=generation.channel[std::size_t(channel)];\n            if(measurePower58)for(int i=1;i<n;++i)sourceFullAc58+=std::norm(model.spectrum[std::size_t(i)]);')
    packed=once(packed,'                if(h==1)nextC1.coefficient[std::size_t(channel)]=value;',
        '                if(measurePower58){sourceAc58+=2.*std::norm(model.spectrum[std::size_t(h)]);targetAc58+=2.*std::norm(value);}\n                if(h==1)nextC1.coefficient[std::size_t(channel)]=value;')
    packed=once(packed,'        if(!adaptiveTransform_.inverseRealPair(',
        '        const auto power58=finishTargetAcPower58(P,F,sourceAc58,targetAc58,sourceFullAc58);\n'
        '        if(power58.appliedScale!=1.)for(int channel=0;channel<2;++channel){\n'
        '            auto& target58=channel==0?wideScratch_:pairedWideScratch_;\n'
        '            applyTargetAcPower58(target58.data(),n,power58.appliedScale);\n'
        '            nextC1.coefficient[std::size_t(channel)]*=power58.appliedScale;\n'
        '            nextC1.peakMagnitude[std::size_t(channel)]*=power58.appliedScale;\n'
        '        }\n        if(!adaptiveTransform_.inverseRealPair(')
    ordinary=once(ordinary,'        Complex* transformed=adaptive?wideScratch_.data():scratch_.data();',
        '        Complex* transformed=adaptive?wideScratch_.data():scratch_.data();\n'
        '        double sourceAc58=0.,targetAc58=0.,sourceFullAc58=0.;\n'
        '        if(targetAcPowerRequested58(P,F)&&!measureOrdinaryTargetAcPower58(generation,P,F,sourceAc58,targetAc58,sourceFullAc58))return false;\n'
        '        const auto power58=finishTargetAcPower58(P,F,sourceAc58,targetAc58,sourceFullAc58);')
    ordinary=once(ordinary,'            if(adaptive){\n                if(!adaptiveTransform_.inverseCommon(',
        '            if(power58.appliedScale!=1.){\n'
        '                applyTargetAcPower58(transformed,n,power58.appliedScale);\n'
        '                nextC1.coefficient[std::size_t(channel)]*=power58.appliedScale;\n'
        '                nextC1.peakMagnitude[std::size_t(channel)]*=power58.appliedScale;\n'
        '            }\n            if(adaptive){\n                if(!adaptiveTransform_.inverseCommon(')
    commit='''        generation.targetAcPower58=power58;
        if(settings_.targetAcPower58!=TargetAcPowerPolicy58::preserveExisting)
            ++targetAcPowerReasonCounts58_[std::size_t(power58.reason)];
'''
    for label in ('packed','ordinary'):
        value=locals()[label]
        value=once(value,'        observation_.targetTableUpdates+=2;',commit+'        observation_.targetTableUpdates+=2;')
        if label=='packed':packed=value
        else:ordinary=value
    text=source[:packed_at]+packed+ordinary+source[capture_at:]
    text=once(text,'struct RealtimeSettings {',API+'struct RealtimeSettings {\n    TargetAcPowerPolicy58 targetAcPower58=TargetAcPowerPolicy58::preserveExisting;')
    text=once(text,'    struct Generation {','    struct Generation {\n        TargetAcPowerObservation58 targetAcPower58{};')
    text=once(text,'    std::array<Generation,2> generations_;','    std::array<Generation,2> generations_;\n    std::array<std::uint64_t,std::size_t(TargetAcPowerReason58::count)> targetAcPowerReasonCounts58_{};')
    marker='#if VOXSHIFT_RESEARCH_PAIRED_REAL_FFT && VOXSHIFT_RUNTIME_PROFILE != 0\n    bool tuneTargetPacked('
    text=once(text,marker,helper+marker)
    text=once(text,'        settings_=settings;',
        '        if(settings.targetAcPower58!=TargetAcPowerPolicy58::preserveExisting\n'
        '            &&settings.targetAcPower58!=TargetAcPowerPolicy58::matchedCarrierStereoMax2)\n'
        '            throw std::invalid_argument("Invalid target AC power58 policy");\n        settings_=settings;')
    text=once(text,'    void reset(const Controls& controls=Controls{})noexcept{',
        '    void reset(const Controls& controls=Controls{})noexcept{\n        targetAcPowerReasonCounts58_.fill(0);')
    # Both profile reset branches share this final whole-generation invalidation.
    reset_marker='        for(auto& generation:generations_)generation.valid=false;'
    if reset_marker in text:
        text=once(text,reset_marker,'        for(auto& generation:generations_){generation.valid=false;generation.targetAcPower58={};}')
    # The nonzero profile resets inside a loop with conditional table reset.
    reset_marker='        for(auto& generation:generations_){\n            generation.valid=false;'
    text=once(text,reset_marker,'        for(auto& generation:generations_){\n            generation.valid=false;generation.targetAcPower58={};')
    return text


def main():
    live=ROOT/'plugins/VoxShift/src/LowLatencyVoiceEngine.h'
    original=live.read_text();candidate=build(original)
    base=HERE/'baseline/LowLatencyVoiceEngine.h';target=HERE/'src/LowLatencyVoiceEngine.h'
    base.write_text(original);target.write_text(candidate)
    patch=''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),fromfile='clean2cd/LowLatencyVoiceEngine.h',tofile='target-power58/LowLatencyVoiceEngine.h'))
    (HERE/'target-power58.patch').write_text(patch)
    print(json.dumps({'baseline_sha256':hashlib.sha256(original.encode()).hexdigest(),'candidate_sha256':hashlib.sha256(candidate.encode()).hexdigest(),'patch_bytes':len(patch)}))


if __name__=='__main__':main()
