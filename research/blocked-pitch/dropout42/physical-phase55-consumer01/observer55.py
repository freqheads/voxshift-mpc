"""Append natural-safe birth metadata to a literal existing280-field observer.

The input must already contain the frozen physical54 method/fields. This does
not change those280 values, the natural51 metadata, request arm or processing.
The root can apply source() to its natural51-readonly + physical54 composition.
"""
PER_GENERATION = [
    'birth_metadata_available', 'birth_status', 'birth_new_harmonic',
    'birth_reference_harmonic', 'birth_physical_hz', 'birth_delta_coordinate',
    'birth_coherence', 'birth_strength', 'birth_contributing_channels',
    'birth_ordinary_drift', 'birth_released_entry', 'birth_partial_release_entry',
    'birth_correspondence_maximum_order', 'birth_separation_margin_hz',
    'target_full_maximum_significant_order',
]
FIELDS = ['h55_' + generation + '_' + name
          for generation in ('new', 'old') for name in PER_GENERATION]
FIELDS += ['h55_observe_available', 'integrated55_compile_enabled']


def source(original):
    def change(before, after):
        nonlocal original
        if original.count(before) != 1:
            raise ValueError('Exactly one physical54 observer context required: ' + before[:80])
        original = original.replace(before, after, 1)

    change('#include "VoxShiftRenderer.h"', '''#include "VoxShiftRenderer.h"
#ifndef VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
#define VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 0
#endif
#ifndef VOXSHIFT_TEST_INTEGRATED_PHASE55
#define VOXSHIFT_TEST_INTEGRATED_PHASE55 0
#endif''')
    method = '''
    static std::array<double,32> integrated55(const RealtimeEngine& e) noexcept {
        std::array<double,32> values;values.fill(std::numeric_limits<double>::quiet_NaN());
        values[30]=double(VOXSHIFT_OBSERVE_INTEGRATED_PHASE55);
        values[31]=double(VOXSHIFT_TEST_INTEGRATED_PHASE55);
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        const RealtimeEngine::Generation* generations[]{&e.generations_[std::size_t(e.current_)],&e.generations_[std::size_t(e.previous_)]};
        for(std::size_t number=0;number<2;++number){
            const auto& g=*generations[number];const std::size_t at=number*15;
            values[at]=double(g.valid);
            if(!g.valid)continue;
            // Births are observed independently of optional fixed110 witnesses.
            values[at+1]=double(g.birth54.status);
            values[at+2]=g.birth54.newHarmonic;values[at+3]=g.birth54.referenceHarmonic;
            values[at+4]=g.birth54.physicalHz;values[at+5]=g.birth54.deltaCoordinate;
            values[at+6]=g.birth54.coherence;values[at+7]=g.birth54.strength;
            values[at+8]=g.birth54.contributingChannels;
            values[at+9]=double(g.birth54.ordinaryDrift);
            values[at+10]=double(g.birthReleasedEntry55);values[at+11]=double(g.birthPartialRelease55);
            values[at+12]=g.birth54.correspondenceMaximumOrder;
            values[at+13]=g.birth54.separationMarginHz;
            values[at+14]=g.targetMaximumSignificant55;
        }
#else
        (void)e;
#endif
        return values;
    }
'''
    change('\n};\n}\n\nnamespace dropout42 {', method + '\n};\n}\n\nnamespace dropout42 {')
    change('    const auto physical54=vox::RealtimeEngineTestAccess::physical54(engine);',
           '    const auto physical54=vox::RealtimeEngineTestAccess::physical54(engine);\n'
           '    const auto integrated55=vox::RealtimeEngineTestAccess::integrated55(engine);')
    separator = ' ' + chr(92) + '\n'
    last = ' X("h54_common_fft_scale",physical54[36])'
    change(last, last + separator + separator.join(
        ' X("' + name + '",integrated55[' + str(i) + '])'
        for i, name in enumerate(FIELDS)))
    change('<<",\\"frames\\":"<<frames',
           '<<",\\"integrated55_compile_enabled\\":"<<VOXSHIFT_TEST_INTEGRATED_PHASE55'
           '<<",\\"integrated55_observe_enabled\\":"<<VOXSHIFT_OBSERVE_INTEGRATED_PHASE55'
           '<<",\\"frames\\":"<<frames')
    return original
