"""Read-only capture-stage derivative of frozen observer48.cpp text.

Generation/field construction is source preparation only. The final observer
scans already-materialized source/target arrays at accepted-capture frames. It
adds no engine table reader, FFT, interpolation or audio processing call.
"""

STAGE_FIELDS = [
    ('available','available'),('sample','sampleIndex'),('attempted','attempted'),
    ('attempt_serial','attemptSerial'),('accepted','accepted'),
    ('qualified_effective','qualifiedEffective'),('used_confirmed','usedConfirmedEvidence'),
    ('legacy_fallback','legacyFallback'),('smoothed_hz','smoothedHz'),
    ('effective_hz','effectiveHz'),('basis_hz','basisHz'),('period','period'),
    ('selected_N','selectedSize'),('before_valid','beforeValid'),
    ('before_generation','beforeGeneration'),('after_generation','afterGeneration'),
    ('before_last_capture','beforeLastCapture'),('before_period','beforePeriod'),
    ('before_N','beforeSize'),
]
EXTREMA_FIELDS = ['capture_tables_available'] + [
    label+'_'+kind+'_'+bound+'_'+channel
    for label in ('new','old') for kind in ('source','target')
    for bound in ('minimum','maximum') for channel in ('l','r')
]
FIELDS = ['h50_stage_'+name for name,_ in STAGE_FIELDS] + ['h50_'+name for name in EXTREMA_FIELDS]
COMMON_PREFIX_COLUMNS = 196


def source(original):
    def change(before, after):
        nonlocal original
        if original.count(before) != 1:
            raise ValueError('One exact observer48 context required: '+before[:90])
        original = original.replace(before, after, 1)

    change('#include "VoxShiftRenderer.h"', '''#include "VoxShiftRenderer.h"
#ifndef VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
#error capture50_requires_explicit_compile_role_0_or_1
#endif
#ifndef VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
#define VOXSHIFT_CAPTURE_STAGE50_AVAILABLE 0
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
#error capture50_observer_requires_ordinary_tables_and_reads
#endif''')
    count = len(FIELDS)
    stage_count = len(STAGE_FIELDS)
    assignments = '\n'.join('        values['+str(i)+']=double(o.'+member+');'
                            for i,(_,member) in enumerate(STAGE_FIELDS))
    extrema = []
    for label,generation in (('new','newer'),('old','older')):
        for kind in ('source','target'):
            for bound in ('minimum','maximum'):
                for channel,number in (('l',0),('r',1)):
                    name = label+'_'+kind+'_'+bound+'_'+channel
                    position = stage_count + EXTREMA_FIELDS.index(name)
                    extrema.append((generation,kind,bound,number,position))
    # A comparison-only scan of each actual stored table; no new sample read.
    scans=[]
    for generation in ('newer','older'):
        for kind in ('source','target'):
            for channel in (0,1):
                lo=next(p for g,k,b,c,p in extrema if (g,k,b,c)==(generation,kind,'minimum',channel))
                hi=next(p for g,k,b,c,p in extrema if (g,k,b,c)==(generation,kind,'maximum',channel))
                scans.append('''        if(GENERATION.valid&&GENERATION.tableSize>0&&GENERATION.tableSize<=RealtimeEngine::MaximumSize){
            const auto& table=GENERATION.channel[CHANNEL].KIND;
            double minimum=double(table[0]),maximum=double(table[0]);
            for(int i=1;i<GENERATION.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
            }
            values[LOW]=minimum;values[HIGH]=maximum;
        }'''.replace('GENERATION',generation).replace('CHANNEL',str(channel)).replace('KIND',kind)
                .replace('LOW',str(lo)).replace('HIGH',str(hi)))
    method='''
    static std::array<double,COUNT> capture50(const RealtimeEngine& e,std::size_t frame) noexcept {
        std::array<double,COUNT> values;
        values.fill(std::numeric_limits<double>::quiet_NaN());
        values[0]=0.;
#if VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
        const auto& o=e.captureRepresentation50Observation_;
ASSIGNMENTS
#endif
        const auto& newer=e.generations_[std::size_t(e.current_)];
        const auto& older=e.generations_[std::size_t(e.previous_)];
        const bool accepted=newer.valid&&newer.captureSample==frame;
        values[EXTSTART]=double(accepted);
        if(!accepted)return values;
SCANS
        return values;
    }
'''.replace('COUNT',str(count)).replace('ASSIGNMENTS',assignments).replace('EXTSTART',str(stage_count)).replace('SCANS','\n'.join(scans))
    change('\n};\n}\n\nnamespace dropout42 {', method+'\n};\n}\n\nnamespace dropout42 {')
    change('    const auto handoff=vox::RealtimeEngineTestAccess::snapshot(engine);',
           '    const auto handoff=vox::RealtimeEngineTestAccess::snapshot(engine);\n    const auto capture50=vox::RealtimeEngineTestAccess::capture50(engine,frame);')
    appended=' \\\n'.join(' X("'+name+'",capture50['+str(i)+'])' for i,name in enumerate(FIELDS))
    change(' X("h48_read_out_model_r",handoff[98])',
           ' X("h48_read_out_model_r",handoff[98]) \\\n'+appended)
    change('<<",\\"frames\\":"<<frames',
           '<<",\\"capture_representation50_compile_enabled\\":"<<VOXSHIFT_TEST_CAPTURE_REPRESENTATION50<<",\\"capture_stage50_available\\":"<<VOXSHIFT_CAPTURE_STAGE50_AVAILABLE<<",\\"frames\\":"<<frames')
    return original
