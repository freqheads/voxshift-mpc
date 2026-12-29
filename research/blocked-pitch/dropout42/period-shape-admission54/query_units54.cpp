// Frozen admission54 pure-vector component controls. No tracker, renderer or audio I/O.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
#define dsp_lab dsp_lab_legacy54
#include "baseline/dsp_lab/runtime_period_hints.hpp"
#undef dsp_lab
#undef DSP_LAB_RUNTIME_PERIOD_HINTS_HPP
#include <dsp_lab/runtime_period_hints.hpp>

namespace {
using dsp_lab::runtime::CrossingPeriodConfig;
using dsp_lab::runtime::CrossingPeriodHints;
using dsp_lab::runtime::PeriodShapeEvidence;
unsigned assertions=0;
void need(bool ok,const char* message) { ++assertions; if(!ok) throw std::runtime_error(message); }
template<class A,class B> bool bits(const A& a,const B& b) {
    static_assert(sizeof(A)==sizeof(B),"field sizes differ"); return std::memcmp(&a,&b,sizeof(a))==0;
}
template<class A,class B> void sameResult(const A& a,const B& b) {
#define EQ(f) need(bits(a.f,b.f),"ordinary crossing result changed: " #f)
    EQ(updated);EQ(crossingDetected);EQ(samplesSeen);EQ(crossingEndingSample);EQ(crossingFraction);
    EQ(lastIntervalSamples);EQ(meanIntervalSamples);EQ(relativeIntervalSpread);EQ(intervalCount);EQ(candidateCount);
    for(std::size_t i=0;i<a.candidates.size();++i) {
        const auto& x=a.candidates[i];const auto& y=b.candidates[i];
#define CE(f) need(bits(x.f,y.f),"ordinary candidate changed: " #f)
        CE(periodSamples);CE(frequencyHz);CE(periodMultiple);CE(supportingIntervals);CE(crossingSupported);
        CE(crossingConfidence);CE(requiredComparisonPairs);CE(comparedPairs);CE(requiredHistorySamples);
        CE(waveformReady);CE(normalizedDifference);CE(waveformConfidence);
#undef CE
    }
#undef EQ
}
void sameQuery(const PeriodShapeEvidence& a,const PeriodShapeEvidence& b) {
#define EQ(f) need(bits(a.f,b.f),"const query replay changed: " #f)
    EQ(available);EQ(samplesSeen);EQ(comparisonPairs);EQ(requiredHistorySamples);EQ(periodSamples);
    EQ(newestRms);EQ(delayedRms);EQ(correlation);
#undef EQ
}
bool close(double a,double b,double tolerance=5e-13) {
    return std::abs(a-b)<=tolerance*std::max({1.,std::abs(a),std::abs(b)});
}
CrossingPeriodConfig config() {
    CrossingPeriodConfig c;c.sampleRate=44100.;c.minHz=65.;c.maxHz=1000.;
    c.hysteresis=.01;c.comparisonPeriods=1.;c.minComparisonPairs=16;c.maxComparisonPairs=1024;return c;
}
void fill(CrossingPeriodHints& h,const std::vector<double>& values) { for(double x:values)h.push(x); }
PeriodShapeEvidence oracle(const std::vector<double>& values,double period,const CrossingPeriodConfig& c) {
    PeriodShapeEvidence out;out.samplesSeen=values.size();out.periodSamples=period;
    out.comparisonPairs=std::size_t(std::clamp(std::ceil(period*c.comparisonPeriods),double(c.minComparisonPairs),double(c.maxComparisonPairs)));
    const auto lag=std::size_t(std::floor(period));const double f=period-double(lag);
    out.requiredHistorySamples=out.comparisonPairs+lag+(f>0.?1:0);
    if(values.size()<out.requiredHistorySamples)return out;
    // Independent long-double centered-vector oracle; direct chronological indexing.
    std::vector<long double> a,b;
    for(std::size_t j=0;j<out.comparisonPairs;++j) {
        const auto end=values.size()-1-j;
        a.push_back((long double)values[end]-(long double)c.center);
        long double delayed=(long double)values[end-lag]-(long double)c.center;
        if(f>0.)delayed+=(long double)f*((long double)values[end-lag-1]-(long double)values[end-lag]);
        b.push_back(delayed);
    }
    long double ma=0.,mb=0.;for(std::size_t j=0;j<a.size();++j){ma+=a[j];mb+=b[j];}
    ma/=a.size();mb/=b.size();long double aa=0.,bb=0.,ab=0.;
    for(std::size_t j=0;j<a.size();++j){const auto x=a[j]-ma,y=b[j]-mb;aa+=x*x;bb+=y*y;ab+=x*y;}
    if(!(aa>0.)||!(bb>0.))return out;
    out.newestRms=double(std::sqrt(aa/a.size()));out.delayedRms=double(std::sqrt(bb/b.size()));
    out.correlation=double(ab/(std::sqrt(aa)*std::sqrt(bb)));out.available=true;return out;
}
void checkOracle(const PeriodShapeEvidence& a,const PeriodShapeEvidence& b) {
    need(a.available&&b.available,"oracle needs complete nonconstant vectors");
    need(a.samplesSeen==b.samplesSeen&&a.comparisonPairs==b.comparisonPairs&&a.requiredHistorySamples==b.requiredHistorySamples,"query support differs from vector oracle");
    need(close(a.newestRms,b.newestRms)&&close(a.delayedRms,b.delayedRms)&&close(a.correlation,b.correlation),"centered statistics differ from long-double vector oracle");
}
void row(const std::string& id,unsigned start,const PeriodShapeEvidence* q=nullptr) {
    static bool first=true;if(!first)std::cout<<",";first=false;
    std::cout<<"{\"id\":\""<<id<<"\",\"passed\":true,\"assertions\":"<<(assertions-start);
    if(q)std::cout<<",\"available\":"<<(q->available?"true":"false")<<",\"clock\":"<<q->samplesSeen
        <<",\"pairs\":"<<q->comparisonPairs<<",\"required_history\":"<<q->requiredHistorySamples
        <<",\"newest_rms\":"<<q->newestRms<<",\"delayed_rms\":"<<q->delayedRms<<",\"correlation\":"<<q->correlation;
    std::cout<<"}";
}
}
int main() {
    try {
        std::cout<<std::setprecision(17)<<"{\"schema\":\"voxshift-admission54-pure-query-unit-v1\",\"cases\":[";
        const auto c=config();CrossingPeriodHints h;unsigned start=assertions;
        auto q=h.periodShapeEvidence(100.,100);need(!q.available&&q.samplesSeen==0,"unprepared query has support");row("unprepared",start,&q);
        start=assertions;h.prepare(c);fill(h,std::vector<double>(240,0.));q=h.periodShapeEvidence(100.,100);
        need(!q.available&&q.samplesSeen==240&&q.comparisonPairs==100&&q.requiredHistorySamples==200,"zero query clock/support changed");row("zero-unavailable",start,&q);
        start=assertions;h.reset();fill(h,std::vector<double>(240,3.));q=h.periodShapeEvidence(100.,100);
        need(!q.available||(q.newestRms<=1e-5&&q.delayedRms<=1e-5),"constant passed consumer RMS policy");row("constant-unavailable-or-policy-rejected",start,&q);
        std::vector<double> positive;for(unsigned i=0;i<100;++i)positive.push_back((int(i%7)-3)*.1+double(i*i%13)*.02);
        for(unsigned i=0;i<100;++i)positive.push_back(3.*positive[i]+.7);
        start=assertions;h.reset();fill(h,positive);q=h.periodShapeEvidence(100.,100);checkOracle(q,oracle(positive,100.,c));
        need(close(q.correlation,1.)&&close(q.newestRms,3.*q.delayedRms),"scaled/DC invariant failed");row("positive-scaled-DC-offset",start,&q);
        start=assertions;auto negative=positive;for(unsigned i=0;i<100;++i)negative[100+i]=-2.*negative[i]+.3;
        h.reset();fill(h,negative);q=h.periodShapeEvidence(100.,100);checkOracle(q,oracle(negative,100.,c));
        need(close(q.correlation,-1.)&&q.correlation<.975,"negative correlation became period support");row("negative-correlation-policy-rejected",start,&q);
        start=assertions;h.reset();fill(h,{positive.begin(),positive.end()-1});q=h.periodShapeEvidence(100.,100);
        need(!q.available&&q.samplesSeen==199&&q.requiredHistorySamples==200,"insufficient history shortened support");
        h.push(positive.back());q=h.periodShapeEvidence(100.,99);need(!q.available&&q.comparisonPairs==100&&q.requiredHistorySamples==200,"budget shortened comparison");
        q=h.periodShapeEvidence(100.,100);need(q.available,"complete bounded history rejected");row("history-and-budget-boundary",start,&q);
        start=assertions;std::vector<double> fractional;for(unsigned i=0;i<1700;++i)fractional.push_back(.11*std::sin(.031*i)+.02*std::cos(.11*i)+.2);
        h.reset();fill(h,fractional);q=h.periodShapeEvidence(100.5,101);checkOracle(q,oracle(fractional,100.5,c));
        need(q.comparisonPairs==101&&q.requiredHistorySamples==202,"fractional support off by one");row("fractional-linear-history-oracle",start,&q);
        start=assertions;for(double p:{c.sampleRate/c.maxHz,c.sampleRate/c.minHz}){q=h.periodShapeEvidence(p,1024);checkOracle(q,oracle(fractional,p,c));}
        for(double p:{0.,-1.,c.sampleRate/c.maxHz-1e-7,c.sampleRate/c.minHz+1e-7,std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::infinity()})need(!h.periodShapeEvidence(p,1024).available,"out-of-bound/nonfinite period accepted");
        auto disabled=c;disabled.verifyWaveform=false;CrossingPeriodHints d;d.prepare(disabled);fill(d,fractional);need(!d.periodShapeEvidence(100.,100).available,"disabled history accepted");row("period-bounds-and-disabled-history",start);
        start=assertions;h.reset();need(h.result().samplesSeen==0&&!h.periodShapeEvidence(100.,100).available,"reset retained query support");
        for(double bad:{std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::infinity(),-std::numeric_limits<double>::infinity(),1e300}) {
            fill(h,positive);h.push(bad);need(h.result().samplesSeen==0&&!h.periodShapeEvidence(100.,100).available,"invalid sample retained history");h.push(.1);need(h.result().samplesSeen==1,"postinvalid clock not restarted");h.reset();
        }row("reset-invalid-sample-clock",start);
        start=assertions;CrossingPeriodHints patched;patched.prepare(c);dsp_lab_legacy54::runtime::CrossingPeriodConfig oldConfig;
        oldConfig.sampleRate=c.sampleRate;oldConfig.minHz=c.minHz;oldConfig.maxHz=c.maxHz;oldConfig.hysteresis=c.hysteresis;
        dsp_lab_legacy54::runtime::CrossingPeriodHints original;original.prepare(oldConfig);
        std::vector<double> written;std::uint32_t rng=0x12345678U;std::uint64_t comparisons=0,queries=0;
        for(unsigned n=0;n<8192;++n) {
            if(n==4000){patched.reset();original.reset();written.clear();}
            rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;
            double x=.2*std::sin(6.2831853071795864769*double(n)/200.5)+.003*(double(rng)/2147483648.-1.);
            if(n==5500)x=std::numeric_limits<double>::quiet_NaN();if(n==6000)x=1e300;
            const auto& a=patched.push(x);const auto& b=original.push(x);sameResult(a,b);++comparisons;
            if(!std::isfinite(x)||std::abs(x)>1e100)written.clear();else written.push_back(x);
            if(n%13==0)for(double period:{44.1,100.,200.5,c.sampleRate/c.minHz}) {
                std::array<unsigned char,sizeof(CrossingPeriodHints)> before{},after{};
                std::memcpy(before.data(),&patched,sizeof(patched));const auto first=patched.periodShapeEvidence(period,1024);
                const auto repeat=patched.periodShapeEvidence(period,1024);std::memcpy(after.data(),&patched,sizeof(patched));
                need(before==after,"const query modified object state");sameResult(patched.result(),original.result());sameQuery(first,repeat);++queries;
                if(first.available)checkOracle(first,oracle(written,period,c));
            }
        }
        need(comparisons==8192&&queries>2000,"legacy/const stream too short");row("legacy-stream-and-const-history-immutability",start);
        std::cout<<"],\"case_count\":10,\"assertions\":"<<assertions<<",\"legacy_sample_comparisons\":"<<comparisons
            <<",\"const_query_replays\":"<<queries<<",\"tracker_samples\":0,\"engine_samples\":0,\"audio_generated\":false,\"device_action\":false,\"CPU_timing_scored\":false}\n";
        return 0;
    }catch(const std::exception& e){std::cerr<<"admission54 pure-query: "<<e.what()<<"\n";return 2;}
}
