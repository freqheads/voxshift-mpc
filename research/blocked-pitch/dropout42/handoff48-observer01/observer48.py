"""Source-only derivative of the frozen native47 direct observer."""

RATE=44100
BODY=5*RATE
START=11025
EDGE1=66167
EDGE2=132323

COMMON=[
 ('clock','double(e.clock_)'),('reset_epoch','double(e.resetEpoch_)'),
 ('actual_hz','e.hz_'),('actual_period','e.rate_/e.hz_'),('pitch_initialized','double(e.pitchInitialized_)'),
 ('last_adaptive_update','double(e.lastAdaptivePitchUpdate_)'),('last_capture','double(e.lastCapture_)'),
 ('last_retune','double(e.lastRetune_)'),('current_index','double(e.current_)'),('previous_index','double(e.previous_)'),
 ('private_blend_position','double(e.blendPosition_)'),('private_blend_length','double(e.blendLength_)'),
 ('gain_coefficient','e.gainCoefficient_'),('voicing_coefficient','e.voicingCoefficient_'),
 ('correlation_l','e.channels_[0].correlation'),('reference_l','e.channels_[0].reference'),
 ('correlation_r','e.channels_[1].correlation'),('reference_r','e.channels_[1].reference'),
]
for label,alias in [('new','newer'),('old','older')]:
    for name,member in [('valid','valid'),('id','id'),('N','tableSize'),('period','period'),('source_hz','sourceHz'),
                        ('start','start'),('phase_offset','phaseOffset'),('target_phase_offset','targetPhaseOffset'),
                        ('capture_sample','captureSample'),('target_sample','targetSample'),
                        ('pitch_ratio','pitchRatio'),('formant_ratio','formantRatio'),('max_harmonic','maximumHarmonic')]:
        COMMON.append((label+'_'+name,'double('+alias+'.'+member+')'))

SEAM=[
 ('view_status','double(v.status)'),('view_sample','double(v.sampleIndex)'),('view_epoch','double(v.resetEpoch)'),
 ('view_rate','v.sampleRate'),('view_requested','double(v.requestEnabled)'),('view_synthetic','double(v.synthetic)'),
 ('view_target_hz','v.targetHz'),('view_target_period','v.periodSamples'),('view_confidence','v.confidence'),
 ('view_has_publication','double(v.hasSyntheticPublication)'),('view_last_publication','double(v.lastSyntheticPublicationSample)'),
 ('natural_confirmed','double(v.naturalConfirmedAvailable)'),('natural_provisional','double(v.naturalProvisional)'),
 ('effective_confirmed','double(v.effectiveConfirmedAvailable)'),('effective_provisional','double(v.effectiveProvisional)'),
]
for label,member in [('local','localEstimate'),('arbitrated','arbitratedEstimate'),('effective','effectiveEstimate')]:
    for name,field in [('hz','frequencyHz'),('period','periodSamples'),('confidence','confidence'),
                       ('ready','ready'),('voiced','voiced'),('updated','updated'),
                       ('sample','estimateSample'),('samples_seen','samplesSeen')]:
        SEAM.append((label+'_'+name,'double(v.'+member+'.'+field+')'))
SEAM += [('read_sample','double(r.sampleIndex)'),('read_tables','double(r.readTables)'),
         ('separate_reads_available','double(r.separateReadsAvailable)'),('read_weight','r.weight')]
for name,member in [('new_source','newSource'),('old_source','oldSource'),('new_target','newTarget'),
                    ('old_target','oldTarget'),('in_model','inModel'),('out_model','outModel')]:
    for channel,suffix in enumerate(('l','r')):
        SEAM.append(('read_'+name+'_'+suffix,'r.'+member+'['+str(channel)+']'))
FIELDS=[('h48_'+name,value) for name,value in COMMON+SEAM]


def source(original):
    def change(before,after):
        nonlocal original
        if original.count(before)!=1:
            raise ValueError('One exact native47 observer context required: '+before[:70])
        original=original.replace(before,after,1)
    change('#include "mpc_plugin.h"','''#ifndef VOXSHIFT_REALTIME_TEST_ACCESS
#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#endif
#if VOXSHIFT_REALTIME_TEST_ACCESS != 1
#error handoff48_requires_explicit_friend_test_access
#endif
#ifndef VOXSHIFT_TEST_APPLIED_PITCH48
#error handoff48_requires_explicit_compile_role_0_or_1
#endif
#include "mpc_plugin.h"''')
    common=',\n            '.join(value for _,value in COMMON)
    seam=',\n            '.join(value for _,value in SEAM)
    unavailable=',\n            '.join('std::numeric_limits<double>::quiet_NaN()' for _ in SEAM)
    friend='''namespace vox {
struct RealtimeEngineTestAccess {
    static void request(RealtimeEngine& e,int arm,std::size_t frame) noexcept {
#if VOXSHIFT_TEST_APPLIED_PITCH48
        auto& request=e.appliedPitch48Request_;
        request.sampleIndex=e.clock_;request.resetEpoch=e.resetEpoch_;request.sampleRate=e.rate_;
        request.enabled=arm!=0 && frame>=START48 && frame<BODY48;
        request.targetHz=arm==2?110.:(arm==3&&frame>=EDGE1_48&&frame<EDGE2_48?110.:220.);
#else
        (void)e;(void)arm;(void)frame;
#endif
    }
    static std::array<double,SIZE48> snapshot(const RealtimeEngine& e) noexcept {
        const auto& newer=e.generations_[std::size_t(e.current_)];
        const auto& older=e.generations_[std::size_t(e.previous_)];
#if VOXSHIFT_TEST_APPLIED_PITCH48
        const auto& v=e.appliedPitch48View_;const auto& r=e.appliedPitch48Reads_;
        return {COMMON48,
            SEAM48};
#else
        return {COMMON48,
            UNAVAILABLE48};
#endif
    }
};
}
'''.replace('BODY48',str(BODY)).replace('START48',str(START)).replace('EDGE1_48',str(EDGE1)).replace('EDGE2_48',str(EDGE2))
    friend=friend.replace('SIZE48',str(len(FIELDS))).replace('COMMON48',common).replace('SEAM48',seam).replace('UNAVAILABLE48',unavailable)
    change('namespace dropout42 {',friend+'\nnamespace dropout42 {')
    fields=' \\\n'.join(' X("'+name+'",handoff['+str(i)+'])' for i,(name,_) in enumerate(FIELDS))
    change(' X("selected_period_samples",local.selected.periodSamples)',
           ' X("selected_period_samples",local.selected.periodSamples) \\\n'+fields)
    change('void observe(vox::RealtimeEngine& engine,std::size_t frame,double* destination){',
        'void observe(vox::RealtimeEngine& engine,std::size_t frame,double* destination){\n    const auto handoff=vox::RealtimeEngineTestAccess::snapshot(engine);')
    change('require(argc==15,','require(argc==16,')
    change('GATE_HZ AM_SECONDS required','GATE_HZ AM_SECONDS ARM48 required')
    change('const double gate=std::stod(argv[13]),am=std::stod(argv[14]);',
        '''const double gate=std::stod(argv[13]),am=std::stod(argv[14]);
        const int arm=std::stoi(argv[15]);require(arm>=0&&arm<=3,"Only off/220/110/script arms planned");
#if !VOXSHIFT_TEST_APPLIED_PITCH48
        require(arm==0,"Unmodified original/macro0 observer permits only request-off");
#endif''')
    tick='                engine->tick(source[2*frame],source[2*frame+1],output[2*frame],output[2*frame+1],current);'
    change(tick,'                vox::RealtimeEngineTestAccess::request(*engine,arm,frame);\n'+tick)
    change('<<",\\"frames\\":"<<frames',
        '<<",\\"handoff48_arm\\":"<<arm<<",\\"handoff48_compile_enabled\\":"<<VOXSHIFT_TEST_APPLIED_PITCH48<<",\\"frames\\":"<<frames')
    return original
