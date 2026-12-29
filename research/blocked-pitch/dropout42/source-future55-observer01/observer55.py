"""Freeze present source-model predictions before their future inputs exist."""
MACRO='VOXSHIFT_OBSERVE_SOURCE_FUTURE55'
ANCHORS=[17796,17922,464889]
HORIZONS=[16,32]
SAMPLES=32
SHIFTS=[0]+[x for magnitude in range(1,17) for x in (-magnitude,magnitude)]
HEADER=['magic','version','anchor_frame','observation_frame','horizon','transport_frames','arm','rate','available','status',
    'prepared_at_anchor','frozen_prediction_frames','current_index','previous_index','blend_weight','anchor_voiced_weight',
    'new_source_hz','old_source_hz','new_N','old_N','new_source_phase','old_source_phase','new_phase_offset','old_phase_offset',
    'new_capture_sample','old_capture_sample','new_start','old_start','new_period','old_period',
    'new_source_support_newest_age_at_anchor','old_source_support_newest_age_at_anchor',
    'new_source_support_latest_raw_index','old_source_support_latest_raw_index',
    'anchor_cached_in_model_l','anchor_cached_in_model_r','zero_offset_anchor_l','zero_offset_anchor_r',
    'anchor_dry_l','anchor_dry_r','observation_dry_l','observation_dry_r','raw_future_latest_l','raw_future_latest_r',
    'source_clock51_enabled','source_arrays_precede_all_future_inputs','first_future_frame','last_future_frame']
STATUS={0:'valid',1:'anchor_model_or_read_unavailable',2:'anchor_is_not_actual_current_birth',3:'source_array_support_reaches_future_input',
    4:'anchor_zero_offset_cache_mismatch',5:'periodic_reader_failed_or_nonfinite',6:'insufficient_written_future_history',
    7:'future_raw_window_failed',8:'future_raw_latest_dry_mismatch'}
RECORD_DOUBLES=48+2*SAMPLES+2*len(SHIFTS)*SAMPLES


def source(original):
    def change(before,after):
        nonlocal original
        if original.count(before)!=1:raise ValueError('One exact observer51 context required: '+before[:80])
        original=original.replace(before,after,1)
    change('#include "VoxShiftRenderer.h"','''#include "VoxShiftRenderer.h"
#ifndef VOXSHIFT_OBSERVE_SOURCE_FUTURE55
#define VOXSHIFT_OBSERVE_SOURCE_FUTURE55 0
#endif
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55 != 0 && VOXSHIFT_OBSERVE_SOURCE_FUTURE55 != 1
#error Source_future55_requires_0_or_1
#endif
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER || !VOXSHIFT_TEST_APPLIED_PITCH48
#error Source_future55_requires_frozen_runtime3_backend6_test_access
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS || VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || VOXSHIFT_TEST_SOURCE_CLOCK51
#error Source_future55_requires_original_SDK_tables_reads_and_global_carrier
#endif
#if VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54 || VOXSHIFT_TEST_FRESH_ENTRY52 || VOXSHIFT_TEST_RELEASED_ENTRY53 || VOXSHIFT_TEST_PHYSICAL_PHASE54 || VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 || VOXSHIFT_OBSERVE_SOURCE_PROJECTION54
#error Source_future55_must_remain_isolated_from_other_interventions
#endif
#endif''')
    method=r'''
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55
    struct Source55Snapshot {
        std::array<double,48> header{};
        std::array<double,2112> prediction{};
        int status=1;
        bool prepared=false;
    };
    static void source55Freeze(Source55Snapshot& s,const RealtimeEngine& e,std::size_t frame,std::size_t frames,int arm) {
        constexpr std::array<int,33> shifts{0,-1,1,-2,2,-3,3,-4,4,-5,5,-6,6,-7,7,-8,8,-9,9,-10,10,-11,11,-12,12,-13,13,-14,14,-15,15,-16,16};
        const double unavailable=std::numeric_limits<double>::quiet_NaN();
        s.header.fill(unavailable);s.prediction.fill(unavailable);s.prepared=true;s.status=0;
        const auto& newer=e.generations_[std::size_t(e.current_)];const auto& older=e.generations_[std::size_t(e.previous_)];
        const auto& cached=e.appliedPitch48Reads_;
        const double phase=e.inputPhase_;
        const auto support=[&](const auto& g){
            const double end=g.start+g.period*(g.tableSize-1.)/g.tableSize;
            return std::floor(double(frame)-end+1.)-RealtimeEngine::Sinc::leftSupport-1.;
        };
        const double newAge=support(newer),oldAge=support(older),newLatest=double(frame)-newAge+1.,oldLatest=double(frame)-oldAge+1.;
        s.header={55.,1.,double(frame),unavailable,unavailable,double(frames),double(arm),e.rate_,0.,0.,1.,32.,
            double(e.current_),double(e.previous_),cached.weight,e.voicedWeight_,newer.sourceHz,older.sourceHz,
            double(newer.tableSize),double(older.tableSize),phase,phase,newer.phaseOffset,older.phaseOffset,
            double(newer.captureSample),double(older.captureSample),newer.start,older.start,newer.period,older.period,
            newAge,oldAge,newLatest,oldLatest,cached.inModel[0],cached.inModel[1],unavailable,unavailable,
            double(e.stems_.dryL),double(e.stems_.dryR),unavailable,unavailable,unavailable,unavailable,0.,0.,double(frame+1),double(frame+32)};
        if(!newer.valid||!older.valid||!cached.readTables||!cached.separateReadsAvailable)s.status=1;
        else if(newer.captureSample!=frame)s.status=2;
        else if(!std::isfinite(newLatest)||!std::isfinite(oldLatest)||!(newLatest<double(frame+1))||!(oldLatest<double(frame+1)))s.status=3;
        if(s.status==0){
            // All predictions are computed at the anchor, before any input at
            // anchor+1..32 has been written. No array/prediction is recomputed.
            const auto& reader=e.selectedReader();
            for(std::size_t channel=0;channel<2&&s.status==0;++channel)
                for(std::size_t shift=0;shift<33&&s.status==0;++shift)
                    for(int future=0;future<=32&&s.status==0;++future){
                        if(future==0&&shift!=0)continue;
                        const int delta=shifts[shift]+future;
                        const double newPhase=delta==0?phase:phase+double(delta)*(newer.sourceHz/e.rate_);
                        const double oldPhase=delta==0?phase:phase+double(delta)*(older.sourceHz/e.rate_);
                        const double newCoordinate=RealtimeEngine::wrapPhase(newPhase+newer.phaseOffset)*newer.tableSize;
                        const double oldCoordinate=RealtimeEngine::wrapPhase(oldPhase+older.phaseOffset)*older.tableSize;
                        double newValue=0.,oldValue=0.;
                        if(!reader.readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,dsp_lab::runtime::SincMixedBackend::neon4>(
                                newer.channel[channel].source.data(),std::size_t(newer.tableSize),newCoordinate,newValue)
                            ||!reader.readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,dsp_lab::runtime::SincMixedBackend::neon4>(
                                older.channel[channel].source.data(),std::size_t(older.tableSize),oldCoordinate,oldValue)){
                            s.status=5;break;
                        }
                        const double value=oldValue+(newValue-oldValue)*cached.weight;
                        if(!std::isfinite(value)){s.status=5;break;}
                        if(future==0){
                            s.header[36+channel]=value;
                            if(std::memcmp(&value,&cached.inModel[channel],sizeof(double))!=0)s.status=4;
                        }else s.prediction[(channel*33+shift)*32+std::size_t(future-1)]=value;
                    }
        }
        s.header[45]=s.status==0?1.:0.;
    }
    static bool source55Tick(std::ostream& stream,std::array<Source55Snapshot,3>& snapshots,const RealtimeEngine& e,
                             std::size_t frame,std::size_t frames,int arm,std::size_t& recordCount) {
        if(frames!=716160||arm!=0)return true;
        constexpr std::array<std::size_t,3> anchors{17796,17922,464889};
        for(std::size_t at=0;at<anchors.size();++at){
            const auto anchor=anchors[at];auto& s=snapshots[at];
            if(frame==anchor)source55Freeze(s,e,frame,frames,arm);
            if(frame!=anchor+16&&frame!=anchor+32)continue;
            const std::size_t horizon=frame-anchor;
            std::array<double,2224> record;record.fill(std::numeric_limits<double>::quiet_NaN());
            std::copy(s.header.begin(),s.header.end(),record.begin());std::copy(s.prediction.begin(),s.prediction.end(),record.begin()+112);
            record[3]=double(frame);record[4]=double(horizon);record[10]=s.prepared?1.:0.;
            record[40]=double(e.stems_.dryL);record[41]=double(e.stems_.dryR);
            int status=s.status;
            if(!s.prepared||e.clock_<horizon)status=6;
            if(status==0){
                for(std::size_t channel=0;channel<2&&status==0;++channel){
                    using Window=dsp_lab::runtime::DelayLine<float>::RawIntegralWindow;
                    using Span=dsp_lab::runtime::DelayLine<float>::ReverseSpan;
                    Window window;Span span;std::size_t consumed=0;
                    if(!e.channels_[channel].raw.underlying().rawIntegralWindow(1,horizon,window)){status=7;break;}
                    while(window.readNextSpan(span))for(std::size_t i=span.size;i>0;--i){
                        if(consumed>=horizon){status=7;break;}
                        record[48+channel*32+(horizon-1-consumed)]=double(span.data[i-1]);++consumed;
                    }
                    if(consumed!=horizon){status=7;break;}
                    record[42+channel]=record[48+channel*32+horizon-1];
                    if(std::memcmp(&record[42+channel],&record[40+channel],sizeof(double))!=0)status=8;
                }
            }
            record[8]=status==0?1.:0.;record[9]=double(status);
            stream.write(reinterpret_cast<const char*>(record.data()),std::streamsize(record.size()*sizeof(double)));
            if(!stream)return false;
            ++recordCount;
        }
        return true;
    }
#endif
'''
    change('\n};\n}\n\nnamespace dropout42 {',method+'\n};\n}\n\nnamespace dropout42 {')
    change('        const auto setupFp=fp();require(setupFp.available&&setupFp.rounding==FE_TONEAREST,"Observed caller RNE required");',
        '''        std::size_t source55Records=0;
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55 && VOXSHIFT_DROPOUT42_TRACE
        std::ofstream source55(tracePath+".future55",std::ios::binary);
        require(bool(source55),"Cannot open owned future55 dump");
        std::array<vox::RealtimeEngineTestAccess::Source55Snapshot,3> source55Snapshots{};
#endif
        const auto setupFp=fp();require(setupFp.available&&setupFp.rounding==FE_TONEAREST,"Observed caller RNE required");''')
    change('                observe(*engine,frame,trace.data()+frame*Columns);',
        '''                observe(*engine,frame,trace.data()+frame*Columns);
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55
                require(vox::RealtimeEngineTestAccess::source55Tick(source55,source55Snapshots,*engine,frame,frames,arm,source55Records),"Cannot write owned future55 dump");
#endif''')
    change('        const auto postloopFp=fp();',
        '''#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55 && VOXSHIFT_DROPOUT42_TRACE
        source55.close();require(bool(source55),"Cannot complete owned future55 dump");
#endif
        const auto postloopFp=fp();''')
    change('<<",\\"frames\\":"<<frames',
        '<<",\\"source_future55_compile_enabled\\":"<<VOXSHIFT_OBSERVE_SOURCE_FUTURE55<<",\\"source_future55_record_doubles\\":2224,\\"source_future55_records\\":"<<source55Records<<",\\"frames\\":"<<frames')
    return original
