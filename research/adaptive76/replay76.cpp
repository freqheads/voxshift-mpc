// VoxShift75 observation replay only. No tracker or renderer is called here.
// Binary transport is private to diagnose76.py; generic DSP remains DSP Lab.
#include <algorithm>
#include <array>
#include <cfenv>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
#include <mpc_plugin.h>
#include <dsp_lab/runtime_delay.hpp>
#include <dsp_lab/runtime_resampling.hpp>
#include <dsp_lab/runtime_period_residual.hpp>

namespace {
constexpr std::size_t Columns=227, QueryColumns=28, PrefixColumns=16;
constexpr std::size_t ScoreColumns=22, ScoreCount=7, PairColumns=96;
constexpr std::size_t OutputColumns=PrefixColumns+ScoreColumns*ScoreCount+24+PairColumns;
constexpr std::size_t MaximumFrames=128000, MaximumQueries=4096;
using Reader=dsp_lab::runtime::WindowedSincReader<double,16,256>;
using Comparison=dsp_lab::runtime::experimental::PeriodResidualComparison;
using Status=dsp_lab::runtime::experimental::PeriodResidualStatus;
using Query=std::array<double,QueryColumns>;
using Output=std::array<double,OutputColumns>;
using Contributions=std::array<std::array<double,3>,32>;
constexpr double NaN=std::numeric_limits<double>::quiet_NaN();
void require(bool ok,const char* message) { if(!ok)throw std::runtime_error(message); }
std::uint64_t integer(double x) {
    require(std::isfinite(x)&&x>=0.&&x<=double(MaximumFrames)&&x==std::floor(x),"Invalid query integer");
    return static_cast<std::uint64_t>(x);
}
bool same(double a,double b) { return std::memcmp(&a,&b,sizeof(double))==0; }
template<class T> void readExact(std::istream& in,T* values,std::size_t count) {
    in.read(reinterpret_cast<char*>(values),std::streamsize(count*sizeof(T)));
    require(bool(in),"Incomplete binary observation");
}
struct Read {
    const dsp_lab::runtime::DelayLine<double>& history;
    const Reader& reader;
    std::size_t written;
    Contributions* samples=nullptr;
    std::size_t calls=0,successes=0,minimumTap=0,maximumTap=0;
    bool operator()(double age,double& output) noexcept {
        ++calls;
        if(!std::isfinite(age))return false;
        const double base=std::floor(age);
        if(base<double(Reader::leftSupport+1)||base+double(Reader::rightSupport)>double(written))return false;
        if(!reader.readHistory(history,history.capacity(),age,output))return false;
        const auto youngest=std::size_t(base)-Reader::leftSupport;
        const auto oldest=std::size_t(base)+Reader::rightSupport;
        if(!successes)minimumTap=youngest;else minimumTap=std::min(minimumTap,youngest);
        maximumTap=std::max(maximumTap,oldest);
        if(samples&&successes<96)(*samples)[successes/3][successes%3]=output;
        ++successes;return true;
    }
};
struct Scored {
    Comparison score{};
    std::size_t calls=0,successes=0,minimumTap=0,maximumTap=0;
    int status=0;
};
template<std::size_t N>
Scored score(const std::array<double,N>& ages,double shortT,double longT,
        double rate,std::size_t written,const dsp_lab::runtime::DelayLine<double>& history,
        const Reader& reader,Contributions* samples=nullptr,bool enforcePhysical=false) {
    Scored result;
    // Diagnostic physical-domain refusal, separate from shared statuses0..5.
    // No clamp, padded samples, extra readiness or period fitting is permitted.
    if(enforcePhysical&&(!std::isfinite(shortT)||!std::isfinite(longT)||shortT<rate/1000.||shortT>rate/65.||
            longT<rate/1000.||longT>rate/65.)) {result.status=6;return result;}
    Read read{history,reader,written,samples};
    result.score=dsp_lab::runtime::experimental::comparePeriodResiduals<N>(
        read,ages.data(),ages.size(),shortT,longT,double(written-Reader::rightSupport));
    result.status=int(result.score.status);result.calls=read.calls;result.successes=read.successes;
    result.minimumTap=read.minimumTap;result.maximumTap=read.maximumTap;return result;
}
Scored denseScore(const std::vector<double>& ages,double shortT,double longT,
        double rate,std::size_t written,const dsp_lab::runtime::DelayLine<double>& history,
        const Reader& reader) {
    Scored result;
    Read read{history,reader,written};
    result.score=dsp_lab::runtime::experimental::comparePeriodResiduals<768>(
        read,ages.data(),ages.size(),shortT,longT,double(written-Reader::rightSupport));
    result.status=int(result.score.status);result.calls=read.calls;result.successes=read.successes;
    result.minimumTap=read.minimumTap;result.maximumTap=read.maximumTap;return result;
}
void appendScore(Output& out,std::size_t& at,const Scored& value,std::size_t pairs,
        double shortT,double longT,double offset) {
    const auto& s=value.score;const bool usable=value.status==0&&s.usable();
    const double mean=usable?s.referenceEnergy/double(pairs):NaN;
    const double rmsFloor=double(pairs)*1.e-10,literalFloor=32.*1.e-10;
    const bool residual=usable&&s.normalizedShort>1.e-6&&s.normalizedShort>4.*s.normalizedLong;
    const bool rmsEnergy=usable&&s.referenceEnergy>rmsFloor;
    const bool literalEnergy=usable&&s.referenceEnergy>literalFloor;
    const std::array<double,ScoreColumns> row{offset,double(value.status),double(pairs),
        s.referenceEnergy,s.shortSquaredError,s.longSquaredError,s.normalizedShort,s.normalizedLong,
        mean,rmsFloor,double(rmsEnergy),double(residual&&rmsEnergy),literalFloor,double(literalEnergy),
        double(residual&&literalEnergy),double(value.calls),double(value.successes),
        double(value.minimumTap),double(value.maximumTap),shortT,longT,double(s.completedPairs)};
    for(double x:row)out[at++]=x;
}
struct Curve {
    std::array<std::uint64_t,3> clock{};
    std::vector<double> values;
    bool present=false;
    void next(std::istream& input) {
        if(input.peek()==std::char_traits<char>::eof()){present=false;return;}
        readExact(input,clock.data(),clock.size());readExact(input,values.data(),values.size());present=true;
    }
};
std::array<double,4> earliest(const std::vector<double>& curve,std::size_t first,
        std::size_t last,double rate) {
    double minimum=std::numeric_limits<double>::infinity();
    for(std::size_t lag=first;lag<=last;++lag){require(std::isfinite(curve[lag]),"Nonfinite queried eligible curve");minimum=std::min(minimum,curve[lag]);}
    require(!(1.-minimum<.90),"Queried curve lacks eligible confidence");
    for(std::size_t lag=first;lag<=last;++lag) {
        const double a=curve[lag-1],b=curve[lag],c=curve[lag+1];
        const bool trough=(lag==first||b<=a)&&(lag==last||b<c);
        if(!trough||b>minimum+.01||1.-b<.90)continue;
        const double denominator=a-2.*b+c;
        const double minimumDisplacement=lag==first?std::min(-.5,std::max(-1.,rate/1000.-double(first))):-.5;
        const double displacement=denominator>0.?std::clamp(.5*(a-c)/denominator,minimumDisplacement,.5):0.;
        const double period=std::clamp(double(lag)+displacement,rate/1000.,rate/65.);
        return {double(lag),period,rate/period,std::clamp(1.-b,0.,1.)};
    }
    throw std::runtime_error("No independent earliest eligible lag");
}
}

int main(int argc,char** argv) {
    try {
        require(argc==10,"RATE MINLAG MAXLAG WINDOW CAPACITY TRACE CURVES QUERIES OUTPUT required");
        const std::size_t rate=std::stoul(argv[1]),first=std::stoul(argv[2]),last=std::stoul(argv[3]);
        const std::size_t window=std::stoul(argv[4]),capacity=std::stoul(argv[5]);
        require((rate==44100||rate==48000)&&first>0&&last<1024&&first<=last,"Unsupported declared geometry");
        require(window>=48&&window<=768&&capacity>window&&capacity<4096,"Unsupported history geometry");
        std::ifstream trace(argv[6],std::ios::binary),curves(argv[7],std::ios::binary),queries(argv[8],std::ios::binary);
        require(bool(trace)&&bool(curves)&&bool(queries),"Missing owned replay input");
        trace.seekg(0,std::ios::end);const auto traceBytes=trace.tellg();trace.seekg(0);
        require(traceBytes>0&&traceBytes%std::streamoff(Columns*sizeof(double))==0,"Invalid full227trace length");
        const auto frames=std::size_t(traceBytes)/Columns/sizeof(double);
        require(frames<=MaximumFrames&&frames%128==0,"Replay frames outside declared bound");
        queries.seekg(0,std::ios::end);const auto queryBytes=queries.tellg();queries.seekg(0);
        require(queryBytes>=0&&queryBytes%std::streamoff(QueryColumns*sizeof(double))==0,"Invalid query length");
        const auto count=std::size_t(queryBytes)/QueryColumns/sizeof(double);require(count<=MaximumQueries,"Query work bound exceeded");
        std::vector<Query> requests(count);if(count)readExact(queries,requests.data(),count);
        for(std::size_t i=0;i<count;++i){for(double x:requests[i])require(std::isfinite(x),"Nonfinite original query field");
            require(integer(requests[i][0])<frames&&(!i||requests[i][0]>requests[i-1][0]),"Queries not strictly chronological");}
        std::ofstream output(argv[9],std::ios::binary);require(bool(output),"Cannot create owned replay output");
        std::array<double,32> ages{};for(std::size_t i=0;i<32;++i)ages[i]=double(8+i*(window-17)/31);
        std::array<double,63> nested{};for(std::size_t i=0;i<32;++i){nested[2*i]=ages[i];if(i<31)nested[2*i+1]=std::floor((ages[i]+ages[i+1])/2.);}
        for(std::size_t i=1;i<nested.size();++i)require(nested[i]>nested[i-1],"Nested ages not distinct");
        std::vector<double> dense;for(std::size_t age=8;age<=window-9;++age)dense.push_back(double(age));
        dsp_lab::runtime::DelayLine<double> history(0.);history.prepare(capacity);
        Reader reader;require(reader.prepareHeapStaged(1.,dsp_lab::runtime::SincPhaseInterpolation::linear),"Cannot prepare shared reader");
        Curve curve;curve.values.resize(last+2);curve.next(curves);
        std::array<double,Columns> row{};std::size_t queryIndex=0;std::uint64_t tapTotal=0;
        require(std::fegetround()==FE_TONEAREST,"Replay requires original RNE mode");
        for(std::size_t begin=0;begin<frames;begin+=128) {
            {mpc::ScopedDenormalsOff denormals;
                for(std::size_t frame=begin;frame<begin+128;++frame) {
                    readExact(trace,row.data(),row.size());
                    require(row[0]==double(frame)&&row[3]==double(frame+1)&&std::isfinite(row[7]),"Replay chronology/feed mismatch");
                    history.write(row[7]); // EXACT age1=current convention, before scoring.
                    if(queryIndex<count&&requests[queryIndex][0]==double(frame)) {
                        const auto& q=requests[queryIndex++];
                        while(curve.present&&curve.clock[0]<frame)curve.next(curves);
                        require(curve.present&&curve.clock[0]==frame&&double(curve.clock[1])==q[1]&&double(curve.clock[2])==q[2],"Query/curve clock mismatch");
                        require(q[1]==double(frame+1)&&integer(q[5])>=2&&integer(q[5])<=8,"Invalid proposal geometry");
                        const auto written=std::min(frame+1,capacity-2);require(double(written)==q[16]&&q[17]==double(written-8),"Written history differs");
                        Contributions samples{};auto original=score(ages,q[8],q[7],double(rate),written,history,reader,&samples);
                        const auto& s=original.score;const auto e=earliest(curve.values,first,last,double(rate));
                        const bool exactEarliest=same(e[0],q[3])&&same(e[1],q[6])&&same(e[2],q[24])&&same(e[3],q[25]);
                        const bool exactOriginal=original.status==int(q[14])&&same(s.referenceEnergy,q[9])&&same(s.shortSquaredError,q[10])&&
                            same(s.longSquaredError,q[11])&&same(s.normalizedShort,q[12])&&same(s.normalizedLong,q[13])&&
                            s.completedPairs==integer(q[19])&&original.calls==integer(q[15])&&original.calls==integer(q[26])&&
                            original.successes==integer(q[27])&&original.minimumTap==integer(q[20])&&original.maximumTap==integer(q[21]);
                        require(exactEarliest&&exactOriginal,"Independent original32 or earliest reconstruction mismatch");
                        Output result{};result.fill(NaN);std::size_t at=PrefixColumns;
                        result[0]=double(frame);result[1]=q[1];result[2]=q[2];result[3]=e[1];result[4]=e[2];result[5]=e[3];
                        result[6]=double(exactEarliest);result[7]=double(exactOriginal);result[8]=double(original.calls);
                        result[9]=double(original.successes);result[10]=double(original.minimumTap);result[11]=double(original.maximumTap);
                        std::uint64_t taps=original.successes*16;
                        appendScore(result,at,original,32,q[8],q[7],0.);
                        auto value=score(nested,q[8],q[7],double(rate),written,history,reader);taps+=value.successes*16;
                        appendScore(result,at,value,63,q[8],q[7],0.);
                        value=denseScore(dense,q[8],q[7],double(rate),written,history,reader);taps+=value.successes*16;
                        appendScore(result,at,value,dense.size(),q[8],q[7],0.);
                        for(const double offset:std::array<double,4>{-.5,-.25,.25,.5}) {
                            const double longT=q[7]+offset,shortT=longT/q[5];
                            value=score(ages,shortT,longT,double(rate),written,history,reader,nullptr,true);taps+=value.successes*16;
                            appendScore(result,at,value,32,shortT,longT,offset);
                        }
                        double quarterE=0.,quarterS=0.,quarterL=0.;Contributions contributions{};
                        for(std::size_t i=0;i<32;++i){const double x=samples[i][0],ds=x-samples[i][1],dl=x-samples[i][2];
                            contributions[i]={x*x,ds*ds,dl*dl};}
                        for(std::size_t quarter=0;quarter<4;++quarter) {
                            double energy=0.,shortError=0.,longError=0.;
                            for(std::size_t i=quarter*8;i<(quarter+1)*8;++i){energy+=contributions[i][0];shortError+=contributions[i][1];longError+=contributions[i][2];}
                            result[at++]=energy;result[at++]=shortError;result[at++]=longError;
                            result[at++]=energy>0.?shortError/(2.*energy):NaN;result[at++]=energy>0.?longError/(2.*energy):NaN;result[at++]=energy/8.;
                            quarterE+=energy;quarterS+=shortError;quarterL+=longError;
                        }
                        result[12]=quarterE;result[13]=quarterS;result[14]=quarterL;result[15]=double(taps);
                        for(const auto& pair:contributions)for(double x:pair)result[at++]=x;
                        require(at==OutputColumns,"Internal replay output schema mismatch");
                        output.write(reinterpret_cast<const char*>(result.data()),std::streamsize(result.size()*sizeof(double)));
                        require(bool(output),"Replay output write failed");tapTotal+=taps;
                    }
                }
            }
            require(std::fegetround()==FE_TONEAREST,"Replay changed original rounding mode");
        }
        require(queryIndex==count,"Not all proposal queries were replayed");output.close();require(bool(output),"Replay output close failed");
        std::cout<<"{\"schema\":\"voxshift76-offline-replay-v1\",\"frames\":"<<frames<<",\"queries\":"<<count
            <<",\"columns\":"<<OutputColumns<<",\"tap_accumulations\":"<<tapTotal
            <<",\"tracker_called\":false,\"renderer_called\":false,\"CPU_timing\":false}\n";
    } catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}
}
