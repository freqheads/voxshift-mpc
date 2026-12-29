"""Retained amplitude/residual decomposition; no waveform reconstruction."""
from pathlib import Path
import json
from dsp_lab.provenance import sha256,write_json

REPO=Path(__file__).resolve().parents[4]
OWN=REPO/'evidence/blocked-pitch/dropout42'
SOURCE=OWN/'natural51-run01/result.json'
SOURCE_SHA='3020a6fb8cb29c71ffed2402ad9757fc07c450a0a24e6689b195ffa062cea939'
ENGINE=REPO/'research/blocked-pitch/dropout42/natural-chronology50-consumer01/src/LowLatencyVoiceEngine.h'
ENGINE_SHA='bcf60804fc809bf2ac9ed65a8f8839f19140815a756b397ae3ef5de2b9e571e7'
OUT=OWN/'amplitude54-retained01'


def rows(t):return {row[0]:dict(zip(t['fields'],row[1])) for row in t['rows']}


def run():
    assert not OUT.exists() and sha256(SOURCE)==SOURCE_SHA and sha256(ENGINE)==ENGINE_SHA
    source=json.loads(SOURCE.read_text());cases=[]
    for case in source['cases']:
        q=case['roles']['SDK-oldglobal']['chronology'];states=rows(q['fixed_baseline_entry_context']);states.update(rows(q['own_whole_transport_peak_context']))
        points=[]
        peakframes={v['first_peak_frame'] for v in q['raw_stem_levels'] if v['partition']=='body' and v['stem'] in ('wet','output')}
        for frame in sorted(peakframes):
            assert frame in states
            v=states[frame]
            for channel in ('l','r'):
                x=v['dry_'+channel];s=v['h48_read_in_model_'+channel];t=v['h48_read_out_model_'+channel]
                g=v['model_gain_'+channel];w=v['voiced_weight'];p=v['periodic_'+channel];i=v['innovation_'+channel];wet=v['wet_'+channel]
                double_sum=x+w*g*(t-s);unity=x+w*(t-s);oracle=(1-w)*x+w*t
                sourcepower=v['h51_new_source_mean_square_'+channel];targetpower=v['h51_new_target_mean_square_'+channel]
                points.append(dict(frame=frame,channel=channel,raw=dict(input=x,source_prediction=s,target_prediction=t,gain=g,voiced_weight=w,
                    periodic=p,innovation=i,wet=wet,correlation=v['h48_correlation_'+channel],reference=v['h48_reference_'+channel]),
                    algebra=dict(double_pre_narrow_sum=double_sum,actual_wet_minus_double_sum=wet-double_sum,
                        raw_source_prediction_error=x-s,gained_source_prediction_error=x-g*s,
                        actual_weighted_prediction=w*g*s,periodic_innovation_product=p*i,
                        instantaneous_cross_square=2*p*i,
                        instantaneous_cross_fraction_of_squared_wet=(2*p*i/(wet*wet)) if wet else None),
                    nonrendered_counterfactuals=dict(unity_gain_at_this_sample=unity,
                        current_gain_departure_from_unity_contribution=double_sum-unity,
                        zero_innovation_at_this_sample=p,
                        current_input_source_oracle_with_resulting_unit_gain=oracle,
                        oracle_minus_actual_wet=oracle-wet,
                        meaning='Arithmetic at frozen x/t/w only, not a new waveform, rerender, audible improvement, fitting or shippable topology'),
                    current_new_table=dict(generation_id=v['h48_new_id'],capture_sample=v['h48_new_capture_sample'],source_mean_square=sourcepower,
                        target_mean_square=targetpower,target_over_source_power=targetpower/sourcepower if sourcepower is not None and sourcepower>0 and targetpower is not None else None)))
        contexts=[]
        for entry in q['model_entries']:
            if entry['frame'] not in (17796,68575,274533):continue
            contexts.append(dict(entry_frame=entry['frame'],support=entry['context'],channels={c:{k:entry['channels'][c][k]
                for k in ('periodic_energy','innovation_energy','signed_cross_term','wet_energy','wet_Float32_narrowing_energy_residual')}
                for c in ('l','r')}))
        cases.append(dict(id=case['id'],selected_complete_body_peak_decompositions=points,existing_fixed_entry_window_cross_terms=contexts))
    report=dict(schema='voxshift-amplitude54-retained-causal-decomposition-v1',status='retained_and_source_only',
        source=dict(path=str(SOURCE),sha256=SOURCE_SHA),engine=dict(path=str(ENGINE),sha256=ENGINE_SHA),
        recipe=dict(path=str(Path(__file__)),sha256=sha256(__file__)),cases=cases,
        source_math=['At capture birth, start=n-34-T and sourcePhase+offset=(n-start)/T modulo1; with T>34 in65..1000Hz, current source read represents approximately input(n-T), including existing interpolation, not current input.',
            'Thus correct carrier tracking cannot alone predict a nonstationary one-cycle envelope/spectral change. A single scalar gain estimates amplitude correlation but cannot correct every per-harmonic phase/envelope change.',
            'The actual wet double algebra is x+w*g*(t-s); periodic/residual constructive addition is a stage relationship, not proof of an incorrect target envelope.',
            'Target harmonic amplitude uses source-envelope samples at h*P/F. A pitch/formant change alters density/weights of energy-bearing harmonics; target/source table power need not equal1. Ratios above1 alone are not a burst diagnosis.',
            'Actual FFT policy stores source/target coefficients at common2048 scale across N; physical realwave partial amplitude is2*C/2048, not2*C/N.'],
        conclusions=['At primary04peak17922, gain close1 contributes only a small fraction of the instantaneous excursion relative to unitygain. Gainclamp or slowerattack alone is not an adequate diagnosis.',
            'Positive innovation adds to positive periodic at that sample, while the retained75ms context cross term is nearzero overall. Broad RMS can miss a short constructive peak.',
            'Raw current source prediction is materially below dry at the peak, consistent with a one-cycle model mismatch; a current-input oracle can isolate this path but deliberately removes unvoiced residual content.',
            'Physical54 phase-carrier/partial continuity and source-oracle54 must be separate controlled interventions. Neither lower output peaks nor table power normalization is accepted as a sound fix.'],
        candidate='Source-only guarded CURRENT_SOURCE_ORACLE54 replaces ordinary inModel with current input before unchangedgain, leaves target/rawread/capture/gates unchanged, and truthfully recordsoracleinModel. Diagnostic only, notproduction.',
        no_audio_waveform_reconstructed=True,no_renderer_compiler_or_device=True,quality_promotion=False)
    OUT.mkdir();write_json(OUT/'result.json',report)
    (OUT/'FINDINGS.md').write_text('''# Remaining amplitude: retained causal findings

The main late peak is not explained by a gain clamp. At frame17,922, raw wet is
periodic1.033390 plus innovation0.151936, with gain1.04705 and voicedweight0.943855.
The source predictor is0.267168 against current input0.415969, while the target
read is1.045663. The JSON retains exact stage algebra and clearly labelled
nonrendered single-sample counterfactuals; these are not replacement audio.

The periodic/residual terms add constructively at that instant. Their signed
cross term over the existing75ms context is near zero overall, so lowering a
whole-window RMS is not an adequate pulse diagnosis. Target/source stored power
is also not an automatic defect: the envelope mapping resamples harmonic
amplitudes at h*P/F. Do not normalize it away merely because its ratio exceeds1.

At a new capture the existing source model reads about one source period behind
the current input. Even an accurate carrier cannot exactly predict a changing
vocal waveform or attack from the previous cycle. A scalar amplitude gain may
not correct changing harmonic shape/phase. The source-only current-input oracle
is a causal diagnostic for this mismatch; it also absorbs unvoiced residual
noise and is explicitly not a production algorithm.

The physical54 controlled test must establish actual physical110 phase/frequency
continuity across220↔110 representation, using causal coefficient/carrier state.
Its baseline already has a clean peak, so peak reduction is not its objective.
No audio, build, renderer, device or production change occurred here.
''')
    print(dict(path=str(OUT/'result.json'),sha256=sha256(OUT/'result.json')))


if __name__=='__main__':run()
