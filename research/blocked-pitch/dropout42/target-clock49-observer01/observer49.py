"""Append read-only fields to frozen, already-generated observer48.cpp text.

This source transformation does not import or mutate the frozen generator.
"""

FIELDS=[
    ('h49_new_target_phase','newer.targetPhase49'),
    ('h49_old_target_phase','older.targetPhase49'),
    ('h49_clock_available','VOXSHIFT_TEST_TARGET_CLOCK49'),
]
COMMON_PREFIX_COLUMNS=196
APPENDED_COLUMN_COUNT=3


def source(original):
    def change(before,after):
        nonlocal original
        if original.count(before)!=1:
            raise ValueError('One exact observer48 context required: '+before[:70])
        original=original.replace(before,after,1)
    change('// Source-only Dropout42 observer. No callback timing or device transport.',
           '// Source-only target-clock49 observer. No callback timing or device transport.')
    change('#include "mpc_plugin.h"',
           '#ifndef VOXSHIFT_TEST_TARGET_CLOCK49\n#error target_clock49_requires_explicit_compile_role_0_or_1\n#endif\n#include "mpc_plugin.h"')
    change('static std::array<double,99> snapshot(const RealtimeEngine& e) noexcept {',
           'static std::array<double,99> snapshot48(const RealtimeEngine& e) noexcept {')
    change('\n};\n}\n\nnamespace dropout42 {',r'''
    static std::array<double,102> snapshot(const RealtimeEngine& e) noexcept {
        const auto prefix=snapshot48(e);
        std::array<double,102> result{};
        for(std::size_t i=0;i<prefix.size();++i)result[i]=prefix[i];
#if VOXSHIFT_TEST_TARGET_CLOCK49
        result[99]=e.generations_[std::size_t(e.current_)].targetPhase49;
        result[100]=e.generations_[std::size_t(e.previous_)].targetPhase49;
        result[101]=1.;
#else
        result[99]=result[100]=std::numeric_limits<double>::quiet_NaN();
        result[101]=0.;
#endif
        return result;
    }
};
}

namespace dropout42 {''')
    change(' X("h48_read_out_model_r",handoff[98])',
           ' X("h48_read_out_model_r",handoff[98]) \\\n X("h49_new_target_phase",handoff[99]) \\\n X("h49_old_target_phase",handoff[100]) \\\n X("h49_clock_available",handoff[101])')
    change('<<",\\"frames\\":"<<frames',
           '<<",\\"target_clock49_compile_enabled\\":"<<VOXSHIFT_TEST_TARGET_CLOCK49<<",\\"frames\\":"<<frames')
    return original
