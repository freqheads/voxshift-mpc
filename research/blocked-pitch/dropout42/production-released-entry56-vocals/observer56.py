"""Thin clean-engine observer; no production instrumentation or audio on import."""
import re

PRE_FIELDS=['pre_clock','pre_cycle_valid','pre_voiced_weight','pre_current_index','pre_previous_index','pre_current_valid','pre_current_id']
PRE_VALUES=['double(e.clock_)','double(e.cycleValid_)','e.voicedWeight_','double(e.current_)','double(e.previous_)',
    'double(e.generations_[std::size_t(e.current_)].valid)','double(e.generations_[std::size_t(e.current_)].id)']
STATE_FIELDS=['clock','reset_epoch','cycle_valid','pitch_initialized','last_adaptive_update','last_capture','last_retune',
    'current_index','previous_index','blend_position','blend_length','gain_coefficient','voicing_coefficient',
    'smoothed_pitch','smoothed_formant','smoothed_drive','smoothed_mix','smoothed_gain','smoothed_bypass',
    'correlation_l','reference_l','correlation_r','reference_r']
STATE_VALUES=['double(e.clock_)','double(e.resetEpoch_)','double(e.cycleValid_)','double(e.pitchInitialized_)',
    'double(e.lastAdaptivePitchUpdate_)','double(e.lastCapture_)','double(e.lastRetune_)','double(e.current_)','double(e.previous_)',
    'double(e.blendPosition_)','double(e.blendLength_)','e.gainCoefficient_','e.voicingCoefficient_',
    'e.pitch_','e.formant_','e.drive_','e.mix_','e.gain_','e.bypass_',
    'e.channels_[0].correlation','e.channels_[0].reference','e.channels_[1].correlation','e.channels_[1].reference']
for name,var in [('new','newer'),('old','older')]:
    for field,expression in [('valid','double({v}.valid)'),('id','double({v}.id)'),('N','double({v}.tableSize)'),
        ('period','{v}.period'),('source_hz','{v}.sourceHz'),('start','{v}.start'),('phase_offset','{v}.phaseOffset'),
        ('target_phase_offset','{v}.targetPhaseOffset'),('capture_sample','double({v}.captureSample)'),
        ('target_sample','double({v}.targetSample)'),('pitch_ratio','{v}.pitchRatio'),('formant_ratio','{v}.formantRatio'),
        ('max_harmonic','double({v}.maximumHarmonic)')]:
        STATE_FIELDS.append(name+'_'+field);STATE_VALUES.append(expression.format(v=var))
STATE_FIELDS+=['read_weight','read_tables']
STATE_VALUES+=['read.weight','double(read.tables)']
for label,var in [('new_source','ns'),('old_source','os'),('new_target','nt'),('old_target','ot'),('in_model','im'),('out_model','om')]:
    for channel,suffix in enumerate(('l','r')):
        STATE_FIELDS.append('read_'+label+'_'+suffix);STATE_VALUES.append('read.'+var+'['+str(channel)+']')
STATE_FIELDS+=['reader_success','reread_stems_exact'];STATE_VALUES+=['double(read.success)','double(read.stemsExact)']


def build(original):
    helpers=original[original.index('namespace dropout42 {\nconstexpr'):original.index('// One row follows')]
    helpers=helpers.replace('namespace dropout42 {','namespace reentry56 {',1)
    base=[x for x in original.splitlines() if x.startswith(' X(')][:97]
    base=[x.rstrip(' \\') for x in base]
    names=[re.match(r' X\("([^"]+)"',x).group(1) for x in base]
    if names[-1]!='selected_period_samples' or len(names)!=97:raise ValueError('Exact original public97-field prefix required')
    unsupported=' X("yin_refined_global_minimum",local.yinRefinedGlobalMinimum)'
    if base.count(unsupported)!=1:raise ValueError('One explicit unsupported historical telemetry expression required')
    base[base.index(unsupported)]=' X("yin_refined_global_minimum",std::numeric_limits<double>::quiet_NaN())'
    appended=['h56_'+name for name in PRE_FIELDS+STATE_FIELDS]
    rows=base+[' X("h56_'+name+'",before['+str(i)+'])' for i,name in enumerate(PRE_FIELDS)]
    rows+=[' X("h56_'+name+'",state['+str(i)+'])' for i,name in enumerate(STATE_FIELDS)]
    separator=' '+chr(92)+'\n'
    source=r'''// Clean live engine observer. No production source or DSP state mutation.
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || VOXSHIFT_REALTIME_TEST_ACCESS != 1
#error Reentry56_requires_existing_compile_time_friend
#endif
#if !defined(VOXSHIFT_REENTRY56_TRACE) || (VOXSHIFT_REENTRY56_TRACE != 0 && VOXSHIFT_REENTRY56_TRACE != 1)
#error Reentry56_requires_explicit_TRACE0_or1
#endif
#include "mpc_plugin.h"
#include "VoxShiftRenderer.h"
#if VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_GUIDED_STEREO_RENDERER || VOXSHIFT_HYBRID_ANALYSIS_WORKER || VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6
#error Reentry56_requires_actual_synchronous_common_profile3_backend6
#endif
#include <array>
#include <cfenv>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <limits>
#include <locale>
#include <memory>
#include <stdexcept>
#include <type_traits>
#include <vector>

namespace vox {
struct RealtimeEngineTestAccess {
    static std::array<double,PRE_COUNT> before(const RealtimeEngine& e) noexcept {
        return {PRE_VALUES};
    }
    struct Read {
        std::array<double,2> ns{},os{},nt{},ot{},im{},om{};
        double weight=1.;bool tables=false,success=true,stemsExact=true;
    };
    static Read reads(const RealtimeEngine& e) noexcept {
        Read r;
        // tick's only following blend mutation is position++ up to length.
        // Thus its actual used min(1,(prePosition+1)/length) is postPosition/length.
        r.weight=std::min(1.,double(e.blendPosition_)/e.blendLength_);
        r.tables=e.settings_.minimumRenderPitchHz==0.||e.voicedWeight_>0.;
        const auto& newer=e.generations_[std::size_t(e.current_)];const auto& older=e.generations_[std::size_t(e.previous_)];
        const auto& reader=e.selectedReader();
        const auto one=[&](const auto& g,std::size_t channel,double phase,bool target,double& value){
            if(!r.tables||!g.valid){value=0.;return true;}
            const auto& table=target?g.channel[channel].target:g.channel[channel].source;
            const double offset=target&&e.settings_.stabilizeTargetPhase?g.targetPhaseOffset:g.phaseOffset;
            const double coordinate=RealtimeEngine::wrapPhase(phase+offset)*g.tableSize;
            return reader.readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,dsp_lab::runtime::SincMixedBackend::neon4>(
                table.data(),std::size_t(g.tableSize),coordinate,value);
        };
        for(std::size_t c=0;c<2;++c){
            r.success=one(newer,c,e.inputPhase_,false,r.ns[c])&&r.success;
            r.success=one(older,c,e.inputPhase_,false,r.os[c])&&r.success;
            r.success=one(newer,c,e.outputPhase_,true,r.nt[c])&&r.success;
            r.success=one(older,c,e.outputPhase_,true,r.ot[c])&&r.success;
            r.im[c]=r.os[c]+(r.ns[c]-r.os[c])*r.weight;
            r.om[c]=r.ot[c]+(r.nt[c]-r.ot[c])*r.weight;
            const double dry=c==0?double(e.stems_.dryL):double(e.stems_.dryR);
            const double predicted=e.voicedWeight_*e.channels_[c].modelGain*r.im[c];
            const double periodic=e.voicedWeight_*e.channels_[c].modelGain*r.om[c],innovation=dry-predicted;
            const float predictedPeriodic=float(periodic),predictedInnovation=float(innovation);
            const float actualPeriodic=c==0?e.stems_.periodicL:e.stems_.periodicR;
            const float actualInnovation=c==0?e.stems_.innovationL:e.stems_.innovationR;
            r.stemsExact=r.stemsExact&&std::memcmp(&predictedPeriodic,&actualPeriodic,sizeof(float))==0
                &&std::memcmp(&predictedInnovation,&actualInnovation,sizeof(float))==0;
        }
        return r;
    }
    static std::array<double,STATE_COUNT> snapshot(const RealtimeEngine& e) noexcept {
        const auto& newer=e.generations_[std::size_t(e.current_)];const auto& older=e.generations_[std::size_t(e.previous_)];
        const auto read=reads(e);
        return {STATE_VALUES};
    }
    static bool currentTables(std::ostream& output,const RealtimeEngine& e,std::size_t frame,std::size_t& records,std::uint64_t& bytes) {
        const auto& g=e.generations_[std::size_t(e.current_)];
        if(!g.valid||g.captureSample!=frame)return true;
        if(g.tableSize<1||g.tableSize>RealtimeEngine::MaximumSize)return false;
        static_assert(std::is_same<RealtimeEngine::PeriodicSample,float>::value,"Actual profile3 Float table bytes required");
        const std::array<std::uint64_t,4> header{std::uint64_t(frame),g.id,std::uint64_t(g.tableSize),std::uint64_t(e.current_)};
        output.write(reinterpret_cast<const char*>(header.data()),std::streamsize(sizeof(header)));
        for(const auto& channel:g.channel){
            output.write(reinterpret_cast<const char*>(channel.source.data()),std::streamsize(g.tableSize*sizeof(float)));
            output.write(reinterpret_cast<const char*>(channel.target.data()),std::streamsize(g.tableSize*sizeof(float)));
        }
        ++records;bytes+=sizeof(header)+4*std::uint64_t(g.tableSize)*sizeof(float);return bool(output);
    }
};
}
'''
    source=source.replace('PRE_COUNT',str(len(PRE_FIELDS))).replace('STATE_COUNT',str(len(STATE_FIELDS)))
    source=source.replace('PRE_VALUES',','.join(PRE_VALUES)).replace('STATE_VALUES',','.join(STATE_VALUES))
    source+=helpers+'#define ENTRY56_FIELDS(X) '+chr(92)+'\n'+separator.join(rows)+'\n'
    source+=r'''
#define ENTRY56_NAME(name,value) name,
constexpr const char* TraceColumns[]={ENTRY56_FIELDS(ENTRY56_NAME)};
#undef ENTRY56_NAME
constexpr std::size_t Columns=sizeof(TraceColumns)/sizeof(*TraceColumns);
#if VOXSHIFT_REENTRY56_TRACE
void observe(const vox::RealtimeEngine& e,std::size_t frame,const std::array<double,PRE_COUNT>& before,double* destination){
    const auto state=vox::RealtimeEngineTestAccess::snapshot(e);
    const auto ob=e.observation();const auto st=e.stems();const auto route=e.renderRoute();
    const auto guidance=e.pitchGuidance();const auto local=e.lastLocalPitchEvidence();const auto schedule=e.captureSchedule();
#define ENTRY56_VALUE(name,value) value,
    const std::array<double,Columns> row{ENTRY56_FIELDS(ENTRY56_VALUE)};
#undef ENTRY56_VALUE
    std::memcpy(destination,row.data(),sizeof(row));
}
#endif
}

int main(int argc,char** argv){
    using namespace reentry56;
    try{
        require(argc==13,"RATE BLOCK TRACE_PATH META_PATH N0 N1 N2 N3 N4 N5 N6 N7 required");
        const int rate=std::stoi(argv[1]);const auto block=std::stoul(argv[2]);
        require(rate==44100&&block==128,"Original natural56 rate44100/block128 required");
        const std::string tracePath=argv[3],metaPath=argv[4];
        require((VOXSHIFT_REENTRY56_TRACE&&tracePath!="-")||(!VOXSHIFT_REENTRY56_TRACE&&tracePath=="-"),"Trace flag/path mismatch");
        std::array<float,8> normalized{};
        for(std::size_t i=0;i<8;++i){normalized[i]=std::stof(argv[5+i]);require(std::isfinite(normalized[i])&&normalized[i]>=0.f&&normalized[i]<=1.f,"Invalid accepted control");}
        const auto params=parameters();const auto initial=controls(params,normalized);
        require(initial.mode==0&&initial.drive==0.&&initial.mix==1.&&!initial.link&&!initial.bypass,"Original Drive0 full-Mix natural control profile required");
        require(initial.pitch==-12.&&initial.formant==-3.,"Original physical Deep House controls required");
        std::vector<float> source;std::array<float,4096> buffer{};
        while(const auto count=std::fread(buffer.data(),sizeof(float),buffer.size(),stdin))source.insert(source.end(),buffer.begin(),buffer.begin()+std::ptrdiff_t(count));
        require(!std::ferror(stdin)&&!source.empty()&&source.size()%256==0,"Complete128-frame stereo input required");
        for(float x:source)require(std::isfinite(x),"Only finite original input is in this cohort");
        const std::size_t frames=source.size()/2;std::vector<float> output(source.size());
        require(frames<(std::uint64_t(1)<<40),"Exact trace integers required");
        std::vector<double> trace;std::size_t tableRecords=0;std::uint64_t tableBytes=0;
#if VOXSHIFT_REENTRY56_TRACE
        trace.resize(frames*Columns);std::ofstream tables(tracePath+".tables56",std::ios::binary);require(bool(tables),"Cannot open owned table dump");
#endif
        const auto setupFp=fp();require(setupFp.available&&setupFp.rounding==FE_TONEAREST,"Observed caller RNE required");
        auto engine=std::make_unique<vox::RealtimeEngine>();const auto settings=voxshift_detail::rollingSettings();
        require(settings.minimumPitchWindowPeriods==1.&&settings.minimumRenderPitchHz==110.&&settings.modelGainTimeSeconds==.00035,"Actual installed rolling settings required");
        engine->prepare(float(rate),settings);engine->reset(initial);engine->reset(initial);
        const auto preloopFp=fp();require(same(setupFp,preloopFp),"Preparation changed caller FP controls");
        Fp callbackFp{};bool stable=true;
        for(std::size_t begin=0;begin<frames;begin+=Block){
            mpc::ScopedDenormalsOff denormalsOff;const auto inside=fp();
            if(begin==0)callbackFp=inside;else stable=stable&&same(callbackFp,inside);
            const auto current=controls(params,normalized);if(begin==0)engine->reset(current);
            for(std::size_t offset=0;offset<Block;++offset){
                const auto frame=begin+offset;
#if VOXSHIFT_REENTRY56_TRACE
                const auto before=vox::RealtimeEngineTestAccess::before(*engine);
#endif
                engine->tick(source[2*frame],source[2*frame+1],output[2*frame],output[2*frame+1],current);
#if VOXSHIFT_REENTRY56_TRACE
                observe(*engine,frame,before,trace.data()+frame*Columns);
                require(vox::RealtimeEngineTestAccess::currentTables(tables,*engine,frame,tableRecords,tableBytes),"Cannot write owned current table bytes");
#endif
            }
            stable=stable&&same(callbackFp,fp());
        }
#if VOXSHIFT_REENTRY56_TRACE
        tables.close();require(bool(tables),"Current table dump close failed");
        std::ofstream dump(tracePath,std::ios::binary);require(bool(dump),"Cannot open owned trace");
        dump.write(reinterpret_cast<const char*>(trace.data()),std::streamsize(trace.size()*sizeof(double)));dump.close();require(bool(dump),"Trace close failed");
#endif
        const auto postloopFp=fp();require(stable&&same(setupFp,postloopFp),"FP lifecycle changed");
        require(engine->latencySamples()==0,"Unexpected output queue");for(float x:output)require(std::isfinite(x),"Nonfinite output");
        std::ofstream meta(metaPath);meta.imbue(std::locale::classic());meta<<std::setprecision(17);
        meta<<"{\"schema\":\"voxshift-clean-entry56-trace-v1\",\"rate\":"<<rate<<",\"block\":"<<Block<<",\"frames\":"<<frames
            <<",\"latency_samples\":0,\"timed\":false,\"trace_enabled\":"<<(VOXSHIFT_REENTRY56_TRACE?"true":"false")
            <<",\"trace_rows\":"<<(VOXSHIFT_REENTRY56_TRACE?frames:0)<<",\"trace_dtype\":\"native_float64\",\"trace_column_count\":"<<Columns<<",\"trace_columns\":[";
        for(std::size_t i=0;i<Columns;++i)meta<<(i?",":"")<<'\"'<<TraceColumns[i]<<'\"';
        meta<<"],\"table_records\":"<<tableRecords<<",\"table_bytes\":"<<tableBytes<<",\"normalized_controls\":[";
        for(std::size_t i=0;i<8;++i)meta<<(i?",":"")<<double(normalized[i]);
        meta<<"],\"plain_controls\":[";for(std::size_t i=0;i<8;++i)meta<<(i?",":"")<<double(params[i].toPlain(normalized[i]));
        meta<<"],\"engine_controls\":{\"gain\":"<<initial.gain<<",\"pitch\":"<<initial.pitch<<",\"formant\":"<<initial.formant
            <<",\"link\":false,\"mode\":"<<initial.mode<<",\"drive\":"<<initial.drive<<",\"mix\":"<<initial.mix<<",\"bypass\":false}"
            <<",\"analysis_band_hz\":[70,15000],\"minimum_pitch_window_periods\":1,\"minimum_render_pitch_hz\":110,\"model_gain_seconds\":0.00035"
            <<",\"synthetic_guidance\":false,\"production_header_instrumented\":false,\"refined_global_minimum_available\":false,\"fp_environment\":{\"caller_controls_preserved\":true,\"callback_controls_stable\":true,\"setup\":";
        writeFp(meta,setupFp);meta<<",\"preloop\":";writeFp(meta,preloopFp);meta<<",\"inside_callback\":";writeFp(meta,callbackFp);
        meta<<",\"postloop\":";writeFp(meta,postloopFp);meta<<"}}\n";meta.close();require(bool(meta),"Metadata close failed");
        require(std::fwrite(output.data(),sizeof(float),output.size(),stdout)==output.size(),"PCM write failed");return 0;
    }catch(const std::exception& error){std::fprintf(stderr,"clean_entry56: %s\n",error.what());return 2;}
}
'''.replace('PRE_COUNT',str(len(PRE_FIELDS)))
    return source,names+appended
