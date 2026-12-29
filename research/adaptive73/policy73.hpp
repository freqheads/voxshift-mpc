// VoxShift diagnostic-only policy observation. SPDX-License-Identifier: MIT
#pragma once
#include <dsp_lab/runtime_parabolic_minimum.hpp>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <limits>
#include <stdexcept>

namespace policy73 {
inline void number(std::ostream& out,double x) {
    if(std::isfinite(x))out<<x;else out<<"null";
}
inline void boolean(std::ostream& out,bool x){out<<(x?"true":"false");}
inline double period(std::size_t lag,std::size_t first,double rate,double a,double b,double c,
                     double& displacement,bool& clipped) {
    const double denominator=a-2.*b+c;
    const double lower=lag==first?std::min(-.5,std::max(-1.,rate/1000.-double(first))):-.5;
    displacement=denominator>0.?std::clamp(.5*(a-c)/denominator,lower,.5):0.;
    const double freePeriod=double(lag)+displacement;
    const double result=std::clamp(freePeriod,rate/1000.,rate/65.);
    clipped=result!=freePeriod;return result;
}

class Observer {
    std::ofstream out_;
    std::uint64_t publications_=0,candidates_=0;
public:
    explicit Observer(const char* path):out_(path) {
        if(!out_)throw std::runtime_error("Cannot open owned policy73 observations");
        out_<<std::setprecision(17);
    }
    void publication(std::size_t frame,double rate,std::size_t first,std::size_t last,
                     const vox::AdaptiveVoiceSettings& settings,const vox::AdaptiveVoiceResult& r,
                     const std::vector<double>& curve,std::size_t shortLag,std::size_t eligibleCount) {
        ++publications_;
        out_<<"{\"schema\":\"voxshift-policy73-publication-v1\",\"frame\":"<<frame
            <<",\"samples_seen\":"<<r.samplesSeen<<",\"estimate_sample\":"<<r.fullRange.estimateSample
            <<",\"first_lag\":"<<first<<",\"last_lag\":"<<last<<",\"original_short_lag\":"<<shortLag
            <<",\"original_eligible_count\":"<<eligibleCount<<",\"actual_chosen_lag\":"<<r.yinSelectedLag
            <<",\"actual_selection_hz\":";number(out_,r.fullRangeSelection.frequencyHz);
        out_<<",\"confirmed_available\":";boolean(out_,r.confirmed.available);
        out_<<",\"confirmed_hz\":";number(out_,r.confirmed.frequencyHz);
        out_<<",\"stable_estimates\":"<<r.stableYinEstimates
            <<",\"crossing_conflict\":";boolean(out_,r.crossingYinConflict);
        out_<<",\"selection_voiced\":";boolean(out_,r.fullRangeSelection.voiced);
        out_<<",\"raw_ready\":";boolean(out_,r.fullRange.ready);
        out_<<",\"raw_voiced\":";boolean(out_,r.fullRange.voiced);
        if(shortLag<first||shortLag>last) {
            out_<<",\"short_reason\":\"no_original_winner\",\"predicted_chosen_lag\":0,\"predicted_period\":0,\"predicted_confidence\":0,\"candidates\":[]}\n";
            return;
        }
        const double a=curve[shortLag-1],b=curve[shortLag],c=curve[shortLag+1];
        double displacement=0.;bool clipped=false;
        const double shortPeriod=period(shortLag,first,rate,a,b,c,displacement,clipped);
        const double selectedOffset=shortPeriod-double(shortLag);
        const bool offsetSupported=std::isfinite(selectedOffset)&&selectedOffset>=-.5&&selectedOffset<=.5;
        dsp_lab::runtime::experimental::ParabolicMinimumResult fit;
        bool attempted=false,positive=false,periodMatches=false;
        const char* shortReason="unsupported_offset";
        if(offsetSupported) {
            attempted=true;
            fit=dsp_lab::runtime::experimental::refineParabolicMinimum3Point(a,b,c,-.5,.5);
            positive=fit.refined()&&std::isfinite(fit.value)&&fit.value>0.;
            periodMatches=positive&&double(shortLag)+fit.offset==shortPeriod;
            shortReason=!positive?"refused_nonpositive_fit":!periodMatches?"fit_period_mismatch":"supported";
        }
        const bool supported=offsetSupported&&positive&&periodMatches;
        out_<<",\"short\":{\"a\":";number(out_,a);out_<<",\"b\":";number(out_,b);out_<<",\"c\":";number(out_,c);
        out_<<",\"period\":";number(out_,shortPeriod);out_<<",\"displacement\":";number(out_,displacement);
        out_<<",\"selected_offset\":";number(out_,selectedOffset);out_<<",\"physical_clipped\":";boolean(out_,clipped);
        out_<<",\"offset_supported\":";boolean(out_,offsetSupported);out_<<",\"fit_attempted\":";boolean(out_,attempted);
        out_<<",\"fit_status\":"<<(attempted?int(fit.status):-1)<<",\"fit_refined\":";boolean(out_,attempted&&fit.refined());
        out_<<",\"fit_usable\":";boolean(out_,attempted&&fit.usable);out_<<",\"fit_value\":";number(out_,attempted?fit.value:std::numeric_limits<double>::quiet_NaN());
        out_<<",\"fit_offset\":";number(out_,attempted?fit.offset:std::numeric_limits<double>::quiet_NaN());
        out_<<",\"fit_positive\":";boolean(out_,positive);out_<<",\"fit_period_exact\":";boolean(out_,periodMatches);
        out_<<"},\"short_reason\":\""<<shortReason<<"\",\"global_minimum\":";number(out_,r.yinGlobalMinimum);
        out_<<",\"candidates\":[";
        bool comma=false;std::size_t predicted=shortLag,nontrough=0;
        double predictedPeriod=shortPeriod,predictedConfidence=std::clamp(1.-b,0.,1.);
        for(std::size_t lag=shortLag+1;lag<=last;++lag) {
            const double left=curve[lag-1],center=curve[lag],right=curve[lag+1];
            const bool trough=(lag==first||center<=left)&&(lag==last||center<right);
            if(!trough){++nontrough;continue;}
            ++candidates_;
            const bool finite=std::isfinite(center),nonnegative=center>=0.;
            const bool near=!(center>r.yinGlobalMinimum+settings.yinGlobalMinimumAbsoluteGap);
            const bool confidence=!(1.-center<settings.minimumYinConfidence);
            const bool score=supported&&fit.value>4.*center;
            double shift=0.;bool laterClipped=false;
            const double laterPeriod=period(lag,first,rate,left,center,right,shift,laterClipped);
            const auto laterFit=dsp_lab::runtime::experimental::refineParabolicMinimum3Point(left,center,right,-.5,.5);
            const double multiple=std::round(laterPeriod/shortPeriod);
            const bool range=multiple>=2.&&multiple<=8.;
            const double distance=std::fabs(1200.*std::log2(laterPeriod/(shortPeriod*multiple)));
            const bool close=laterPeriod>0.&&shortPeriod*multiple>0.&&distance<=settings.stableCents;
            const bool originalEligible=finite&&near&&confidence;
            const bool eligible=originalEligible&&nonnegative;
            const bool accepted=supported&&eligible&&score&&range&&close;
            const bool reached=supported&&predicted==shortLag;
            const char* reason=!supported?"short_abstention":!reached?"not_reached_after_acceptance":!finite?"nonfinite_center":!nonnegative?"negative_center":
                !near?"near_global_gap":!confidence?"integer_confidence":!score?"relative_score":
                !range?"multiple_range":!close?"multiple_cents":"accepted";
            if(accepted&&predicted==shortLag){predicted=lag;predictedPeriod=laterPeriod;predictedConfidence=std::clamp(1.-center,0.,1.);}
            if(comma)out_<<',';comma=true;
            out_<<"{\"lag\":"<<lag<<",\"a\":";number(out_,left);out_<<",\"b\":";number(out_,center);out_<<",\"c\":";number(out_,right);
            out_<<",\"finite\":";boolean(out_,finite);out_<<",\"nonnegative\":";boolean(out_,nonnegative);
            out_<<",\"near\":";boolean(out_,near);out_<<",\"confidence\":";boolean(out_,confidence);
            out_<<",\"original_eligible\":";boolean(out_,originalEligible);
            out_<<",\"eligible\":";boolean(out_,eligible);out_<<",\"score_applicable\":";boolean(out_,supported);out_<<",\"score_pass\":";boolean(out_,score);
            out_<<",\"four_center\":";number(out_,4.*center);out_<<",\"score_margin\":";number(out_,supported?fit.value-4.*center:std::numeric_limits<double>::quiet_NaN());
            out_<<",\"period\":";number(out_,laterPeriod);out_<<",\"displacement\":";number(out_,shift);
            out_<<",\"physical_clipped\":";boolean(out_,laterClipped);out_<<",\"multiple\":";number(out_,multiple);
            out_<<",\"fit_status\":"<<int(laterFit.status)<<",\"fit_refined\":";boolean(out_,laterFit.refined());
            out_<<",\"fit_positive\":";boolean(out_,laterFit.refined()&&std::isfinite(laterFit.value)&&laterFit.value>0.);
            out_<<",\"fit_usable\":";boolean(out_,laterFit.usable);out_<<",\"fit_value\":";number(out_,laterFit.value);
            out_<<",\"fit_offset\":";number(out_,laterFit.offset);out_<<",\"fit_period_exact\":";boolean(out_,double(lag)+laterFit.offset==laterPeriod);
            out_<<",\"multiple_range\":";boolean(out_,range);out_<<",\"distance_cents\":";number(out_,distance);
            out_<<",\"multiple_close\":";boolean(out_,close);out_<<",\"would_accept\":";boolean(out_,accepted);
            out_<<",\"scan_reached\":";boolean(out_,reached);
            out_<<",\"effective_reason\":\""<<reason<<"\"}";
        }
        out_<<"],\"nontrough_later_lags\":"<<nontrough<<",\"predicted_chosen_lag\":"<<predicted
            <<",\"predicted_period\":";number(out_,predictedPeriod);
        out_<<",\"predicted_confidence\":";number(out_,predictedConfidence);out_<<"}\n";
    }
    void close(){out_.close();if(!out_)throw std::runtime_error("Policy73 observation write failed");}
    void metadata(std::ostream& out)const{
        out<<"{\"schema\":\"voxshift-policy73-observer-v1\",\"publications\":"<<publications_
           <<",\"later_trough_records\":"<<candidates_<<",\"truth_input\":false,\"changes_tracker\":false}";
    }
};
}
