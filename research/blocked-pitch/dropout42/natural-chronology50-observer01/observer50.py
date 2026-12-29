"""Read-only natural50 derivative of the already generated observer48 source.

This module transforms source text only. It neither imports the old experiment
nor compiles, renders, decodes audio, accesses a key or touches a preview.
"""

BASE_CPP_SHA256 = '57d5333029d0c67e810666c0b54ac58ef121a1d138042c7beb5fe6c7eb7029a1'
COMMON_PREFIX_COLUMNS = 196
APPENDED_FIELDS = (('n50_output_gain', 'e.gain_'),)


def source(original):
    def change(before, after):
        nonlocal original
        if original.count(before) != 1:
            raise ValueError('One exact observer48 context required: ' + before[:70])
        original = original.replace(before, after, 1)

    change('// Source-only Dropout42 observer. No callback timing or device transport.',
           '// Source-only natural50 observer. No callback timing or device transport.')
    change('#include "mpc_plugin.h"',
           '#if VOXSHIFT_TEST_APPLIED_PITCH48 != 1\n'
           '#error Natural50_requires_diagnostic_views_enabled_but_requests_always_off\n'
           '#endif\n#include "mpc_plugin.h"')
    change('request.enabled=arm!=0 && frame>=11025 && frame<220500;',
           'request.enabled=false; // Natural50 never supplies pitch guidance.')
    change('request.targetHz=arm==2?110.:(arm==3&&frame>=66167&&frame<132323?110.:220.);',
           'request.targetHz=0.; // Disabled request; not source-frequency evidence.')
    change('static std::array<double,99> snapshot(const RealtimeEngine& e) noexcept {',
           'static std::array<double,99> snapshot48(const RealtimeEngine& e) noexcept {')
    change('\n};\n}\n\nnamespace dropout42 {', r'''
    static std::array<double,100> snapshot(const RealtimeEngine& e) noexcept {
        const auto prefix=snapshot48(e);
        std::array<double,100> result{};
        for(std::size_t i=0;i<prefix.size();++i)result[i]=prefix[i];
        result[99]=e.gain_;
        return result;
    }
};
}

namespace dropout42 {''')
    change(' X("h48_read_out_model_r",handoff[98])',
           ' X("h48_read_out_model_r",handoff[98]) \\\n X("n50_output_gain",handoff[99])')
    change('const int arm=std::stoi(argv[15]);require(arm>=0&&arm<=3,"Only off/220/110/script arms planned");',
           'const int arm=std::stoi(argv[15]);require(arm==0,"Natural50 forbids synthetic guidance");')
    change('<<",\\"frames\\":"<<frames',
           '<<",\\"natural50_readonly_observer\\":true,\\"frames\\":"<<frames')
    return original
