"""Read-only physical110 coefficient/carrier witness, preserving common243."""
PER_GENERATION=['witness_available','target_carrier','witness_harmonic','captured_partial_hz',
 'coefficient_l_real','coefficient_l_imag','coefficient_r_real','coefficient_r_imag','source_lattice',
 'birth_status','birth_new_harmonic','birth_reference_harmonic','birth_physical_hz','birth_delta_coordinate',
 'birth_coherence','birth_strength','birth_contributing_channels']
FIELDS=['h54_'+g+'_'+name for g in ('new','old') for name in PER_GENERATION]
FIELDS+=['h54_observe_available','h54_clock_available','h54_common_fft_scale']


def source(original):
    def change(before,after):
        nonlocal original
        if original.count(before)!=1:raise ValueError('Exactly one observer51 context required: '+before[:80])
        original=original.replace(before,after,1)
    change('#include "VoxShiftRenderer.h"','''#include "VoxShiftRenderer.h"
#ifndef VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
#error physical54_observation_flag_must_be_explicit
#endif
#ifndef VOXSHIFT_TEST_PHYSICAL_PHASE54
#error physical54_clock_flag_must_be_explicit
#endif''')
    method='''
    static std::array<double,37> physical54(const RealtimeEngine& e) noexcept {
        std::array<double,37> values;values.fill(std::numeric_limits<double>::quiet_NaN());
        values[34]=double(VOXSHIFT_OBSERVE_PHYSICAL_PHASE54);values[35]=double(VOXSHIFT_TEST_PHYSICAL_PHASE54);values[36]=2048.;
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
        const RealtimeEngine::Generation* generations[]{&e.generations_[std::size_t(e.current_)],&e.generations_[std::size_t(e.previous_)]};
        for(std::size_t number=0;number<2;++number){
            const auto& g=*generations[number];const std::size_t at=number*17;values[at]=0.;
            if(!g.valid||!std::isfinite(g.sourceHz)||!std::isfinite(g.pitchRatio)||g.sourceHz<=0.||g.pitchRatio<=0.)continue;
            const auto harmonic=std::lround(110./(g.sourceHz*g.pitchRatio));
            if(harmonic<1||harmonic>64)continue;
            values[at]=1.;values[at+2]=double(harmonic);values[at+3]=harmonic*g.sourceHz*g.pitchRatio;
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
            values[at+1]=g.targetPhase54;
            values[at+8]=double(g.sourceLattice54);values[at+9]=double(g.birth54.status);
            values[at+10]=g.birth54.newHarmonic;values[at+11]=g.birth54.referenceHarmonic;
            values[at+12]=g.birth54.physicalHz;values[at+13]=g.birth54.deltaCoordinate;
            values[at+14]=g.birth54.coherence;values[at+15]=g.birth54.strength;values[at+16]=g.birth54.contributingChannels;
#else
            values[at+1]=e.outputPhase_;
#endif
            const auto left=g.targetLines54[0][std::size_t(harmonic)],right=g.targetLines54[1][std::size_t(harmonic)];
            values[at+4]=left.real();values[at+5]=left.imag();values[at+6]=right.real();values[at+7]=right.imag();
        }
#else
        (void)e;
#endif
        return values;
    }
'''
    change('\n};\n}\n\nnamespace dropout42 {',method+'\n};\n}\n\nnamespace dropout42 {')
    change('    const auto source51=vox::RealtimeEngineTestAccess::source51(engine);',
           '    const auto source51=vox::RealtimeEngineTestAccess::source51(engine);\n    const auto physical54=vox::RealtimeEngineTestAccess::physical54(engine);')
    separator=' '+chr(92)+'\n'
    change(' X("h51_old_target_mean_square_r",capture50[43])',
           ' X("h51_old_target_mean_square_r",capture50[43])'+separator+separator.join(' X("'+name+'",physical54['+str(i)+'])' for i,name in enumerate(FIELDS)))
    change('<<",\\"frames\\":"<<frames',
           '<<",\\"physical54_observe_enabled\\":"<<VOXSHIFT_OBSERVE_PHYSICAL_PHASE54<<",\\"physical54_clock_enabled\\":"<<VOXSHIFT_TEST_PHYSICAL_PHASE54<<",\\"frames\\":"<<frames')
    return original
