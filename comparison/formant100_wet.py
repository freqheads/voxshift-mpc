#!/usr/bin/env python3
"""Generate isolated 48-kHz-only Track B projects; evaluate only explicitly selected B081.

VoxShift-specific DSP/source generator; SDK compilation, transport and metrics stay
in formant100/DSP Lab. No installed/default source or shared engine is modified.
"""
import argparse
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import formant100
from dsp_lab.provenance import sha256 as digest, write_json as write

ROOT=Path(__file__).resolve().parents[1]
SCRATCH=Path('/private/tmp/voxshift-f100-wet-v2')
COLOR=ROOT/'evidence/formant-100/neutral-color-fit.json'
FIT=ROOT/'evidence/formant-100/startup-fit.json'
FIT_SOURCE=ROOT/'evidence/formant-100/fit_startup.py'
FROZEN_PARENT=ROOT/'evidence/formant-100/sources/released-parent'

def replace_checked(s,old,new):
    if s.count(old)!=1: raise ValueError('Expected unique frozen engine patch anchor: '+old[:90])
    return s.replace(old,new)

def header(color,fit,placement,quadratic):
    taps=','.join(format(x,'.17g') for x in color['compact_filter']['fir_taps'])
    amps=','.join(format(x,'.17g') for x in fit['amplitudes'])
    poles=','.join(format(x,'.17g') for x in fit['poles'])
    return f'''// VoxShift experimental Track B; coefficients audited in wet-provenance.json.
// Qualified domain: 48000 Hz only. No claim for other rates/blocks/hardware.
#pragma once
#include <array>
#include <cstdint>
namespace vox {{
struct ReferenceWet {{
    static constexpr bool pre={str(placement=='pre').lower()};
    std::array<std::array<double,360>,2> delay{{}};
    std::array<std::array<double,25>,2> fir{{}};
    std::array<std::array<float,369>,2> dry{{}};
    std::array<double,2> dcX{{}},dcY{{}},sqX{{}},sqY{{}};
    std::array<double,3> startupState{{{amps}}};
    unsigned delayPos=0,firPos=0,dryPos=0;
    std::uint64_t clock=0;
    static constexpr std::array<double,25> taps{{{taps}}};
    static constexpr std::array<double,3> poles{{{poles}}};
    void reset(){{ *this=ReferenceWet{{}}; }}
    float color(int ch,float input){{
        // Existing grain/STFT delay N=2048 plus 360 plus FIR peak 11=2419.
        double x=delay[ch][delayPos];delay[ch][delayPos]=input;
        fir[ch][firPos]=x;double v=0;
        for(unsigned k=0;k<25;++k)v+=taps[k]*fir[ch][(firPos+25-k)%25];
        double u=v-dcX[ch]+0.9950680977800199*dcY[ch];dcX[ch]=v;dcY[ch]=u;
        double q=u*u;double z=q-sqX[ch]+0.9998691088730915*sqY[ch];sqX[ch]=q;sqY[ch]=z;
        return static_cast<float>(0.9648510192601224*u+{('0.24084195433059702*z' if quadratic else '0.0*z')});
    }}
    float dryDelay(int ch,float x){{float y=dry[ch][dryPos];dry[ch][dryPos]=x;return y;}}
    float startup()const{{
        if(clock<33)return 0;
        return static_cast<float>({fit['offset']:.17g}+startupState[0]+startupState[1]+startupState[2]);
    }}
    void advance(){{
        if(clock>=33)for(unsigned j=0;j<3;++j)startupState[j]*=poles[j];
        ++clock;delayPos=(delayPos+1)%360;firPos=(firPos+1)%25;dryPos=(dryPos+1)%369;
    }}
}};
}}
'''

def patch(s):
    s=replace_checked(s,'#include <algorithm>','#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2\n#include "ReferenceWet.h"\n#endif\n#include <algorithm>')
    s=replace_checked(s,'    FFT fft_;Tracker tracker_;','    FFT fft_;Tracker tracker_;\n#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2\n    ReferenceWet referenceWet_;\n#endif')
    s=replace_checked(s,'    static constexpr int latency=N;','''#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
    // Host-reported vendor latency; measured neutral wet peak is 2419.
    static constexpr int latency=2417;
#else
    static constexpr int latency=N;
#endif''')
    s=replace_checked(s,'        clock_=0;markIndex_.fill(0);markCount_.fill(0);grainMix_.fill(0);','        clock_=0;markIndex_.fill(0);markCount_.fill(0);grainMix_.fill(0);\n        referenceWet_.reset();')
    anchor='        tracker_.push((left+right)*0.5f);'
    s=replace_checked(s,anchor,'''        const float rawDry[2]={left,right};
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        // Preserve original raw dry; color only wet input before grains/STFT.
        if(ReferenceWet::pre){left=referenceWet_.color(0,left);right=referenceWet_.color(1,right);}
#endif
'''+anchor)
    # Frozen experiments still use the original statement. Current source uses
    # the shared read-before-write kernel; accept exactly one reviewed layout.
    legacy='float dry=s.dry[pos_];s.dry[pos_]=in[ch];s.input[pos_]=in[ch];'
    shared='float dry=dsp_lab::runtime::exchangeDelay(s.dry,std::size_t(pos_),in[ch]);s.input[pos_]=in[ch];'
    if s.count(legacy)+s.count(shared)!=1:
        raise ValueError('Expected unique frozen engine dry-delay patch anchor')
    anchor=legacy if legacy in s else shared
    replacement=('float dry=s.dry[pos_];s.dry[pos_]=rawDry[ch];s.input[pos_]=in[ch];'
                 if anchor==legacy else
                 'float dry=dsp_lab::runtime::exchangeDelay(s.dry,std::size_t(pos_),rawDry[ch]);s.input[pos_]=in[ch];')
    s=replace_checked(s,anchor,replacement+'''
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
            dry=referenceWet_.dryDelay(ch,dry);
#endif''')
    s=replace_checked(s,'            float driven=saturate(wet,drive_);','''#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
            if(!ReferenceWet::pre)wet=referenceWet_.color(ch,wet);
            // One shared generative additive startup after all wet DSP, before drive/mix.
            wet+=referenceWet_.startup();
#endif
            float driven=saturate(wet,drive_);''')
    s=replace_checked(s,'        ++clock_;','        ++clock_;referenceWet_.advance();')
    return s

def generate(best_parent=None, *, output=SCRATCH, frozen_project=None, color_path=COLOR, fit_path=FIT, fit_source=FIT_SOURCE):
    """Generate opt-in projects; explicit paths never alter frozen candidate math."""
    SCRATCH=Path(output)
    COLOR=Path(color_path);FIT=Path(fit_path);FIT_SOURCE=Path(fit_source)
    # Historical B086/B088 hashes must survive subsequent production fixes.
    # SOURCE.json records the original parent revision and its file hashes.
    source=Path(frozen_project) if frozen_project else FROZEN_PARENT
    SCRATCH.mkdir(parents=True,exist_ok=True)
    frozen=SCRATCH/'frozen-central'
    if not frozen.exists():
        shutil.copytree(source,frozen,ignore=shutil.ignore_patterns('build','__pycache__'))
        shutil.copy2(FIT,SCRATCH/'startup-fit.json');shutil.copy2(FIT_SOURCE,SCRATCH/'fit_startup.py')
    color=json.loads(COLOR.read_text());fit=json.loads(FIT.read_text())
    a=json.loads((ROOT/'evidence/formant-100/candidates.json').read_text())['candidates']
    if best_parent is not None and not 9<=best_parent<=80:raise ValueError('Best parent must be A009..080 selected after complete grid')
    declarations=[]
    for i in range(8):
        number=81+i;parent=9 if i<4 else best_parent
        placement='post' if i%4<2 else 'pre';quadratic=bool(i%2)
        row={'agent_number':number,'candidate_id':f'B{number:03d}','track':'B','parent':None if parent is None else f'A{parent:03d}',
             'placement':placement,'polynomial_order':2 if quadratic else 1,'qualified_sample_rate':48000,
             'startup_model':'fixed generative three-real-pole exponential recurrence','status':'pending_post_grid_parent' if parent is None else 'generated'}
        if parent is not None:
            definitions=next(c['definitions'] for c in a if c['agent_number']==parent)
            row['definitions']=definitions
            project=SCRATCH/f'B{number:03d}'
            if project.exists():
                existing=json.loads((project/'wet-provenance.json').read_text())
                if existing['declaration']!=row:raise ValueError('Refusing to overwrite different existing B project')
            else:
                project.mkdir();shutil.copytree(frozen/'src',project/'src');shutil.copy2(frozen/'plugin.json',project/'plugin.json')
                engine=project/'src/VoiceEngine.h';engine.write_text(patch(engine.read_text()))
                abi=project/'src/VoxShift.cpp'
                abi.write_text(replace_checked(abi.read_text(),'i.latencySamples=vox::N;','i.latencySamples=vox::Engine::latency;'))
                (project/'src/ReferenceWet.h').write_text(header(color,fit,placement,quadratic))
                write(project/'wet-provenance.json',{'declaration':row,'startup_fit':fit,
                    'fit_source':str(FIT_SOURCE),'fit_source_sha256':digest(FIT_SOURCE),'color_source':str(COLOR),'color_source_sha256':digest(COLOR),
                    'generator_source_sha256':digest(Path(__file__)),'source_sha256':{str(p.relative_to(project)):digest(p) for p in sorted((project/'src').rglob('*')) if p.is_file()},'frozen_source_sha256':{str(p.relative_to(frozen)):digest(p) for p in sorted(frozen.rglob('*')) if p.is_file()},
                    'latency':{'reported':2417,'original_engine':2048,'residual_color_delay':360,'fir_peak':11,'expected_neutral_wet_peak':2419,'extra_dry':369,'total_dry':2417},
                    'limits':'48kHz only; development reference fidelity; no listening/identity/installed model qualification'})
            row['project_dir']=str(project)
        declarations.append(row)
    write(SCRATCH/'candidates.json',{'protocol':'f100-track-b-fixed-color-startup-v1','selection_data':'All 42 existing archived cases are development','candidates':declarations})
    return declarations

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--best-parent',type=int)
    parser.add_argument('--output',type=Path,required=True,help='output directory for generated projects')
    parser.add_argument('--frozen-project',type=Path,default=FROZEN_PARENT)
    parser.add_argument('--color-fit',type=Path,default=COLOR)
    parser.add_argument('--startup-fit',type=Path,default=FIT)
    parser.add_argument('--evaluate-b081',action='store_true');args=parser.parse_args()
    rows=generate(args.best_parent,output=args.output,frozen_project=args.frozen_project,color_path=args.color_fit,fit_path=args.startup_fit)
    if args.evaluate_b081:
        formant100.run(SimpleNamespace(candidates=args.output/'candidates.json',candidate_id='81',project_dir=Path(rows[0]['project_dir']),output=args.output/'B081-score',plan=False))
    else:print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
