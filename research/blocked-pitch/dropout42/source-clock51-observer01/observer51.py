"""Append source-clock and accepted-table energy observations to capture50.

The eight energy values share the existing accepted-table extrema scans. They
use double sum(value*value)/N, without a table reader, FFT or DSP state write.
The first 232 trace field expressions remain literal capture50 expressions.
"""
CLOCK_FIELDS=['h51_new_source_phase','h51_old_source_phase','h51_clock_available']
ENERGY_FIELDS=['h51_'+generation+'_'+kind+'_mean_square_'+channel
               for generation in ('new','old') for kind in ('source','target')
               for channel in ('l','r')]
FIELDS=CLOCK_FIELDS+ENERGY_FIELDS


def source(original):
    def change(before,after):
        nonlocal original
        if original.count(before)!=1:raise ValueError('One exact capture50 observer context required: '+before[:80])
        original=original.replace(before,after,1)
    change('#include "VoxShiftRenderer.h"','''#include "VoxShiftRenderer.h"
#ifndef VOXSHIFT_TEST_SOURCE_CLOCK51
#error source_clock51_requires_explicit_compile_role_0_or_1
#endif''')
    change('static std::array<double,36> capture50(',
           'static std::array<double,44> capture50(')
    change('        std::array<double,36> values;',
           '        std::array<double,44> values;')
    # Reuse each existing scan; no second pass or new generic statistic helper.
    energy=36
    for generation in ('newer','older'):
        for kind in ('source','target'):
            for channel in (0,1):
                before='''            const auto& table=GENERATION.channel[CHANNEL].KIND;
            double minimum=double(table[0]),maximum=double(table[0]);
            for(int i=1;i<GENERATION.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
            }'''.replace('GENERATION',generation).replace('CHANNEL',str(channel)).replace('KIND',kind)
                after=before.replace('            for(int i=1;',
                    '            double sumSquares=double(table[0])*double(table[0]);\n            for(int i=1;')
                after=after.replace('                minimum=std::min(minimum,value);maximum=std::max(maximum,value);',
                    '                minimum=std::min(minimum,value);maximum=std::max(maximum,value);\n                sumSquares+=value*value;')
                after+='\n            values['+str(energy)+']=sumSquares/double('+generation+'.tableSize);'
                change(before,after);energy+=1
    change('\n};\n}\n\nnamespace dropout42 {','''
    static std::array<double,3> source51(const RealtimeEngine& e) noexcept {
#if VOXSHIFT_TEST_SOURCE_CLOCK51
        return {e.generations_[std::size_t(e.current_)].sourcePhase51,
                e.generations_[std::size_t(e.previous_)].sourcePhase51,1.};
#else
        (void)e;
        return {std::numeric_limits<double>::quiet_NaN(),
                std::numeric_limits<double>::quiet_NaN(),0.};
#endif
    }
};
}

namespace dropout42 {''')
    change('    const auto capture50=vox::RealtimeEngineTestAccess::capture50(engine,frame);',
           '    const auto capture50=vox::RealtimeEngineTestAccess::capture50(engine,frame);\n    const auto source51=vox::RealtimeEngineTestAccess::source51(engine);')
    appended=[' X("'+name+'",source51['+str(i)+'])' for i,name in enumerate(CLOCK_FIELDS)]
    appended+=[' X("'+name+'",capture50['+str(36+i)+'])' for i,name in enumerate(ENERGY_FIELDS)]
    separator=' '+chr(92)+'\n'
    change(' X("h50_old_target_maximum_r",capture50[35])',
           ' X("h50_old_target_maximum_r",capture50[35])'+separator+separator.join(appended))
    change('<<",\\"frames\\":"<<frames',
           '<<",\\"source_clock51_compile_enabled\\":"<<VOXSHIFT_TEST_SOURCE_CLOCK51<<",\\"frames\\":"<<frames')
    return original
