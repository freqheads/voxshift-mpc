"""Source-only fixed-frame source-prediction dump; no rendering on import."""
MACRO='VOXSHIFT_OBSERVE_SOURCE_PROJECTION54'
SAMPLES=128
SHIFTS=[0]+[x for magnitude in range(1,17) for x in (-magnitude,magnitude)]
HEADER=['magic','version','frame','transport_frames','arm','rate','available','status','current_index','previous_index',
        'blend_weight','voiced_weight','new_source_hz','old_source_hz','new_N','old_N','new_source_carrier','old_source_carrier',
        'new_phase_offset','old_phase_offset','new_capture_sample','old_capture_sample','source_support_newest_age',
        'cached_in_model_l','cached_in_model_r','current_dry_l','current_dry_r','raw_latest_l','raw_latest_r',
        'zero_offset_latest_l','zero_offset_latest_r','source_clock51_enabled']
STATUS={0:'valid',1:'model_or_read_unavailable',2:'insufficient_written_history',3:'holdout_overlaps_raw_table_support',
        4:'raw_window_failed',5:'periodic_read_failed',6:'zero_offset_current_cache_mismatch',7:'raw_current_dry_mismatch'}
FRAMES={'controlled229376_arm3':[66166,66167,66233,132323],
        'natural04_716160_arm0':[17796,17922,464889],
        'natural06_1327104_arm0':[68575,274533,838119]}
RECORD_DOUBLES=len(HEADER)+2*SAMPLES+2*len(SHIFTS)*SAMPLES


def source(original):
    def change(before,after):
        nonlocal original
        if original.count(before)!=1:raise ValueError('Exactly one observer51 context required: '+before[:80])
        original=original.replace(before,after,1)
    change('#include "VoxShiftRenderer.h"','''#include "VoxShiftRenderer.h"
#ifndef VOXSHIFT_OBSERVE_SOURCE_PROJECTION54
#define VOXSHIFT_OBSERVE_SOURCE_PROJECTION54 0
#endif
#if VOXSHIFT_OBSERVE_SOURCE_PROJECTION54 != 0 && VOXSHIFT_OBSERVE_SOURCE_PROJECTION54 != 1
#error VOXSHIFT_OBSERVE_SOURCE_PROJECTION54_requires_0_or_1
#endif
#if VOXSHIFT_OBSERVE_SOURCE_PROJECTION54
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER || !VOXSHIFT_TEST_APPLIED_PITCH48
#error Source_projection54_requires_test_views_runtime3_backend6_nohybrid
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
#error Source_projection54_requires_ordinary_tables_and_reads
#endif
#if defined(VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54) && VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54
#error Source_projection54_observes_actual_table_predictor_not_current_input_oracle
#endif
#endif''')
    method=r'''
#if VOXSHIFT_OBSERVE_SOURCE_PROJECTION54
    static bool source54Selected(std::size_t frame,std::size_t frames,int arm) noexcept {
        if(frames==229376&&arm==3)return frame==66166||frame==66167||frame==66233||frame==132323;
        if(frames==716160&&arm==0)return frame==17796||frame==17922||frame==464889;
        if(frames==1327104&&arm==0)return frame==68575||frame==274533||frame==838119;
        return false;
    }
    static bool source54(std::ostream& stream,const RealtimeEngine& e,std::size_t frame,std::size_t frames,int arm) {
        constexpr std::size_t Header=32,Count=128,ShiftCount=33,Total=8736;
        constexpr std::array<int,ShiftCount> shifts{0,-1,1,-2,2,-3,3,-4,4,-5,5,-6,6,-7,7,-8,8,-9,9,-10,10,-11,11,-12,12,-13,13,-14,14,-15,15,-16,16};
        std::vector<double> values(Total,std::numeric_limits<double>::quiet_NaN());
        const auto& newer=e.generations_[std::size_t(e.current_)];
        const auto& older=e.generations_[std::size_t(e.previous_)];
        const auto& cached=e.appliedPitch48Reads_;
#if VOXSHIFT_TEST_SOURCE_CLOCK51
        const double newerPhase=newer.sourcePhase51,olderPhase=older.sourcePhase51;
#else
        const double newerPhase=e.inputPhase_,olderPhase=e.inputPhase_;
#endif
        const std::array<double,Header> header{54.,1.,double(frame),double(frames),double(arm),e.rate_,0.,0.,
            double(e.current_),double(e.previous_),cached.weight,e.voicedWeight_,newer.sourceHz,older.sourceHz,
            double(newer.tableSize),double(older.tableSize),newerPhase,olderPhase,newer.phaseOffset,older.phaseOffset,
            double(newer.captureSample),double(older.captureSample),e.observation_.sourceSupportNewestAgeSamples,
            cached.inModel[0],cached.inModel[1],double(e.stems_.dryL),double(e.stems_.dryR),
            std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::quiet_NaN(),double(VOXSHIFT_TEST_SOURCE_CLOCK51)};
        std::copy(header.begin(),header.end(),values.begin());
        int status=0;
        if(!newer.valid||!older.valid||!cached.readTables||!cached.separateReadsAvailable)status=1;
        else if(e.clock_<Count)status=2;
        else if(!(e.observation_.sourceSupportNewestAgeSamples>16.))status=3;
        if(status==0){
            for(int channel=0;channel<2;++channel){
                using Window=dsp_lab::runtime::DelayLine<float>::RawIntegralWindow;
                using Span=dsp_lab::runtime::DelayLine<float>::ReverseSpan;
                Window window;
                if(!e.channels_[std::size_t(channel)].raw.underlying().rawIntegralWindow(1,Count,window)){status=4;break;}
                Span span;std::size_t consumed=0;
                while(window.readNextSpan(span))for(std::size_t at=span.size;at>0;--at){
                    if(consumed>=Count){status=4;break;}
                    values[Header+std::size_t(channel)*Count+(Count-1-consumed)]=double(span.data[at-1]);++consumed;
                }
                if(consumed!=Count){status=4;break;}
                values[27+channel]=values[Header+std::size_t(channel)*Count+Count-1];
                const double dry=channel==0?double(e.stems_.dryL):double(e.stems_.dryR);
                if(std::memcmp(&values[27+channel],&dry,sizeof(double))!=0){status=7;break;}
                for(std::size_t shift=0;shift<ShiftCount&&status==0;++shift)for(std::size_t sample=0;sample<Count&&status==0;++sample){
                    const int age=int(Count-1-sample),delta=shifts[shift];
                    const double newPhase=delta==0&&age==0?newerPhase:newerPhase+double(delta-age)*(newer.sourceHz/e.rate_);
                    const double oldPhase=delta==0&&age==0?olderPhase:olderPhase+double(delta-age)*(older.sourceHz/e.rate_);
                    double newValue=0.,oldValue=0.;
                    const double newCoordinate=RealtimeEngine::wrapPhase(newPhase+newer.phaseOffset)*newer.tableSize;
                    const double oldCoordinate=RealtimeEngine::wrapPhase(oldPhase+older.phaseOffset)*older.tableSize;
                    const auto& reader=e.selectedReader();
                    if(!reader.readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,dsp_lab::runtime::SincMixedBackend::neon4>(
                           newer.channel[std::size_t(channel)].source.data(),std::size_t(newer.tableSize),newCoordinate,newValue)
                       ||!reader.readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,dsp_lab::runtime::SincMixedBackend::neon4>(
                           older.channel[std::size_t(channel)].source.data(),std::size_t(older.tableSize),oldCoordinate,oldValue)){
                        status=5;break;
                    }
                    values[Header+2*Count+(std::size_t(channel)*ShiftCount+shift)*Count+sample]=oldValue+(newValue-oldValue)*cached.weight;
                }
                values[29+channel]=values[Header+2*Count+std::size_t(channel)*ShiftCount*Count+Count-1];
                if(status)break;
                if(std::memcmp(&values[29+channel],&cached.inModel[std::size_t(channel)],sizeof(double))!=0){status=6;break;}
            }
        }
        values[6]=status==0?1.:0.;values[7]=double(status);
        stream.write(reinterpret_cast<const char*>(values.data()),std::streamsize(values.size()*sizeof(double)));
        return bool(stream);
    }
#endif
'''
    change('\n};\n}\n\nnamespace dropout42 {',method+'\n};\n}\n\nnamespace dropout42 {')
    change('        const auto setupFp=fp();require(setupFp.available&&setupFp.rounding==FE_TONEAREST,"Observed caller RNE required");',
           '''        std::size_t projection54Records=0;
#if VOXSHIFT_OBSERVE_SOURCE_PROJECTION54 && VOXSHIFT_DROPOUT42_TRACE
        std::ofstream projection54(tracePath+".source54",std::ios::binary);
        require(bool(projection54),"Cannot open owned source54 dump");
#endif
        const auto setupFp=fp();require(setupFp.available&&setupFp.rounding==FE_TONEAREST,"Observed caller RNE required");''')
    change('                observe(*engine,frame,trace.data()+frame*Columns);',
           '''                observe(*engine,frame,trace.data()+frame*Columns);
#if VOXSHIFT_OBSERVE_SOURCE_PROJECTION54
                if(vox::RealtimeEngineTestAccess::source54Selected(frame,frames,arm)){
                    require(vox::RealtimeEngineTestAccess::source54(projection54,*engine,frame,frames,arm),"Cannot write owned source54 dump");
                    ++projection54Records;
                }
#endif''')
    change('        const auto postloopFp=fp();',
           '''#if VOXSHIFT_OBSERVE_SOURCE_PROJECTION54 && VOXSHIFT_DROPOUT42_TRACE
        projection54.close();require(bool(projection54),"Cannot complete owned source54 dump");
#endif
        const auto postloopFp=fp();''')
    change('<<",\\"frames\\":"<<frames',
           '<<",\\"source_projection54_compile_enabled\\":"<<VOXSHIFT_OBSERVE_SOURCE_PROJECTION54<<",\\"source_projection54_record_doubles\\":8736,\\"source_projection54_records\\":"<<projection54Records<<",\\"frames\\":"<<frames')
    return original
