#!/usr/bin/env python3
"""Generate 80 opt-in clock-integrated epoch models, with separate exact B088.

Plugin-specific model equations only; no capture, build, fitting or private input.
"""
import argparse
from itertools import product
import json
from pathlib import Path
import shutil

from dsp_lab.provenance import sha256, write_json
import formant100_wet as wet
from formant200_models import tree_hashes

ALPHAS = (0., .25, .5, .75)
READ_PHASES = (-.5, -.25, 0., .25, .5)
EPOCHS = ('global', 'onset')
TAPERS = ('hann', 'triangle')
EQUATIONS = {
    'period': 'T(k)=sr/max(65,tracker.hz(k))',
    'epoch_clock': 'p=-alpha at reset; k>0: p+=1/T(k); if p>=0 emit m=k-p*T(k), then p-=1',
    'onset': 'on voiced onset reset p=-alpha, skip increment; alpha=0 emits m=k',
    'global': 'integrate through unvoiced gaps; emit only when voiced',
    'source': 'q=m+r*(t-m)+delta*g(F)*T_m; t=clock-N',
    'near_neutral': 'g(F)=min(1,abs(smoothed formant_)/1 semitone); engineering regularization, all abs(F)>=1 unchanged',
    'half_support': 'S=T_m/r; |t-m|<S',
    'window_hann': 'w=.5+.5*cos(pi*(t-m)/S)',
    'window_triangle': 'w=1-abs((t-m)/S)',
    'output': 'sqrt(r)*sum_m(w*x(q)); cubic Catmull-Rom, no weight normalization',
    'availability': 'use grains only if at least one stored mark has abs(r*(t-m)/T_m)<1 and a valid full cubic source stencil; no weight threshold',
    'safety': 'Tmax=sr/65; E=(abs(r-1)/r+abs(delta))*Tmax; require max(Tmax/r,E)+3<N and N+E+3<History; exact cubic stencil guard retained',
}
IDENTIFIABILITY = (
    'For constant T and symmetric w, M/P phase identifies alpha+delta only modulo half cycles; '
    'P and M depend separately on alpha/delta across harmonic order. Parameters are declared '
    'algorithm choices, not uniquely identified reference internals. Tracker/onset states may '
    'change with input phase. No per-case gain, phase or delay fitting. Near-zero regularization '
    'is not an identified reference law: requested +/-0.01 reads back 0; actual +/-0.1 '
    'has substantial measured phase shifts. Dynamic epoch irregularity and exact-zero '
    'grain bypass still require transition validation.')


def grid():
    rows = []
    for number, (alpha, delta, epoch, taper) in enumerate(
            product(ALPHAS, READ_PHASES, EPOCHS, TAPERS), 5):
        rows.append({
            'agent_number': number, 'candidate_id': f'D{number:03d}', 'track': 'D',
            'parent': 'B088', 'alpha': alpha, 'read_phase_delta': delta,
            'epoch': epoch, 'taper': taper, 'support_scale': 1.,
            'gain_exponent': .5, 'placement': 'pre', 'polynomial_order': 2,
            'exact_anchor': None, 'qualified_sample_rate': 48000,
            'definitions': {'VOXSHIFT_EXPERIMENTAL_FORMANT': 2,
                'F100_EPOCH': 2 if epoch == 'global' else 3,
                'F100_TAPER': 0 if taper == 'hann' else 2,
                'F100_SUPPORT': 0, 'F100_INTERPOLATION': 1},
        })
    return rows


def patch_grain(source, alpha, delta, epoch):
    """Replace peak marks with independent fractional integrated-clock marks.

    The period maximum covers every stored mark, including abrupt tracker
    changes. A second exact guard rejects unavailable or overwritten cubic
    stencil samples. Ring size 128 retains over 5888 samples of fastest legal
    48-kHz epochs (minimum period 46), exceeding N+max(S)=3525 samples.
    """
    if alpha not in ALPHAS or delta not in READ_PHASES or epoch not in EPOCHS:
        raise ValueError('Parameters must belong to the declared F300 grid')
    replace = wet.replace_checked
    source = replace(source, 'static constexpr int History=16384, Marks=64;',
                     'static constexpr int History=16384, Marks=128;')
    start = source.index('    void pitchMarks(int ch){')
    end = source.index('    float grainSample(int ch,float ratio)const{', start)
    # Clock cycles lie in [-1,0) after emission; interpolate the crossing within
    # the interval ending at the current sample. Alpha is a positive epoch lag.
    onset = epoch == 'onset'
    clock = f'''    void pitchMarks(int ch){{
        const auto& tracker=grainTrackers_[ch];
        const double period=sr_/std::max(65.f,tracker.hz);
        const bool onset=tracker.voiced&&!epochVoiced_[ch];
        epochVoiced_[ch]=tracker.voiced;
        const bool restart={str(onset).lower()}&&onset;
        if(restart)epochPhase_[ch]=-{alpha:.17g};
        if(clock_>0&&!restart)epochPhase_[ch]+=1.0/period;
        const bool crossed=epochPhase_[ch]>=0;
        const double remainder=epochPhase_[ch];
        if(crossed)epochPhase_[ch]-=1;
        // Remove stale marks before any unvoiced return; never reuse an epoch
        // whose neighborhood belongs to overwritten history after a long gap.
        while(markCount_[ch]>0){{
            const int oldest=(markIndex_[ch]+Marks-markCount_[ch])%Marks;
            if(marks_[ch][oldest].at>=clock_-History+2)break;
            --markCount_[ch];
        }}
        if(!tracker.voiced||!crossed)return;
        const double at=static_cast<double>(clock_)-remainder*period;
        if(at>=0)addMark(ch,at,period);
    }}
'''
    source = source[:start]+clock+source[end:]
    source = replace(source, 'epochPhase_.fill(0);epochVoiced_.fill(false);',
                     f'epochPhase_.fill(-{alpha:.17g});epochVoiced_.fill(false);')
    source = replace(source,
        '// Sampling remains m+r*(t-m)+(r-1)*T (fixed phase offset 1).',
        '// F300 independent read phase: q=m+r*(t-m)+delta*g(F)*T_m.')
    source = replace(source,
        'sum+=w*historySample(ch,mark.at+ratio*distance+1.0f*(ratio-1)*mark.period);',
        f'sum+=w*historySample(ch,mark.at+ratio*distance+({delta:.17g})*std::min(1.f,std::fabs(formant_))*mark.period);')
    source = replace(source, 'const auto& mark=marks_[ch][i];',
                     'const auto& mark=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+i)%Marks];')
    # Do not crossfade the STFT toward an empty grain sum during acquisition
    # or gaps. Availability uses support and the exact interpolation stencil,
    # never a signal level, fitted gain, or arbitrary audibility threshold.
    helper = f'''    bool grainAvailable(int ch,float ratio)const{{
        const double delayed=static_cast<double>(clock_)-N;
        for(int j=0;j<markCount_[ch];++j){{
            const auto& mark=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+j)%Marks];
            const double distance=delayed-mark.at;
            if(std::fabs(ratio*distance/mark.period)>=1)continue;
            const double at=mark.at+ratio*distance+({delta:.17g})*std::min(1.f,std::fabs(formant_))*mark.period;
            const auto i=static_cast<std::int64_t>(std::floor(at));
            if(i>=1&&i+2<=clock_&&i-1>=clock_-History+2)return true;
        }}
        return false;
    }}
'''
    source = replace(source, '    float grainSample(int ch,float ratio)const{',
                     helper+'    float grainSample(int ch,float ratio)const{')
    source = replace(source, '        float ratio=std::pow(2.f,bound(formant_,-12,12)/12);',
                     '        float ratio=std::pow(2.f,bound(formant_,-12,12)/12);\n        const bool grainAvailableNow[2]={grainAvailable(0,ratio),grainAvailable(1,ratio)};')
    start = source.index('#if F100_SUPPORT == 0 && F100_INTERPOLATION == 0 && F100_EPOCH == 0')
    end = source.index('            const bool grainActive=', start)
    source = source[:start]+f'''            // Bound every stored T_m, not only the current tracker period.
            const float maximumPeriod=sr_/65.f;
            const float sourceExcursion=(std::fabs(ratio-1)/ratio+{abs(delta):.17g}f)*maximumPeriod;
            const float required=std::max(maximumPeriod/ratio,sourceExcursion)+3.f;
            const bool retained=N+sourceExcursion+3.f<History;
'''+source[end:]
    source = replace(source, 'tracker.voiced&&required<N&&markCount_[ch]>=3;',
                     'tracker.voiced&&required<N&&retained&&markCount_[ch]>=3&&grainAvailableNow[ch];')
    source = replace(source, 'if(grainMix_[ch]>1.e-7f)wet+=',
                     'if(grainAvailableNow[ch]&&grainMix_[ch]>1.e-7f)wet+=')
    # Avoid an invalid C++ literal 0f; all other generated scalar literals use
    # decimal values or double expressions.
    return source.replace('+0f)*maximumPeriod;', '+0.0f)*maximumPeriod;')


def generate(*, output, frozen_project=None, color_path=wet.COLOR,
             fit_path=wet.FIT, fit_source=wet.FIT_SOURCE):
    """Generate into a fresh directory; preserve B088 as a separate control."""
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    parents = wet.generate(22, output=output/'track-b-parents',
        frozen_project=frozen_project, color_path=color_path,
        fit_path=fit_path, fit_source=fit_source)
    parent = next(r for r in parents if r['candidate_id'] == 'B088')
    parent_project = Path(parent['project_dir'])
    frozen = json.loads((wet.ROOT/'evidence/formant-100/finalists-frozen.json').read_text())
    incumbent = next(r for r in frozen['candidates'] if r['candidate_id'] == 'B088')
    expected = {Path(p).name: h for p, h in incumbent['source_sha256'].items()}
    if tree_hashes(parent_project/'src') != expected:
        raise ValueError('Exact B088 source hash verification failed')
    control = output/'B088-control'
    shutil.copytree(parent_project, control)
    anchor = {**parent, 'project_dir': str(control), 'exact_anchor': 'B088',
              'source_sha256': {'src/'+k: v for k, v in expected.items()},
              'binary_control': 'must build independently with exact B088 definitions; no grid member is B088'}
    rows = grid()
    for row in rows:
        project = output/row['candidate_id']
        shutil.copytree(parent_project, project)
        engine = project/'src/VoiceEngine.h'
        engine.write_text(patch_grain(engine.read_text(), row['alpha'],
                                     row['read_phase_delta'], row['epoch']))
        row['project_dir'] = str(project)
        (project/'wet-provenance.json').unlink()
        write_json(project/'model-provenance.json', {
            'declaration': row, 'equations': EQUATIONS,
            'identifiability': IDENTIFIABILITY,
            'source_sha256': {'src/'+k: v for k, v in tree_hashes(project/'src').items()},
            'manifest_sha256': sha256(project/'plugin.json'),
            'generator_sha256': sha256(Path(__file__)),
            'parent_generator_sha256': sha256(Path(wet.__file__)),
            'parent_model_provenance': json.loads((parent_project/'wet-provenance.json').read_text()),
            'causality_bound': EQUATIONS['safety'],
            'reset': 'clock=0; phases=-alpha; voicing=false; histories, marks and wet/startup state reset',
            'selection_data': 'All F100/F200 data are development; no new private F300 access',
            'limits': '48 kHz only; no sonic identity, listening or hardware qualification',
        })
    manifest = {'protocol': 'f300-integrated-epoch-independent-read-phase-v1',
        'equations': EQUATIONS, 'identifiability': IDENTIFIABILITY,
        'separate_controls': [anchor], 'candidates': rows,
        'selection_data': 'All F100/F200 data are development; no new private F300 access'}
    write_json(output/'candidates.json', manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--frozen-project', type=Path, default=wet.ROOT/'plugins/VoxShift')
    args = parser.parse_args()
    manifest = generate(output=args.output, frozen_project=args.frozen_project)
    print(json.dumps({'manifest': str(args.output/'candidates.json'),
                      'count': len(manifest['candidates']),
                      'separate_controls': ['B088']}, indent=2))


if __name__ == '__main__':
    main()
