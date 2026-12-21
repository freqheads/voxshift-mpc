#!/usr/bin/env python3
"""Attribute compiler-specific differences by restoring one frozen block at a time.

Diagnostic only: acceptance remains tests/runtime_reuse.py. Restored code comes
from the hash-pinned historical original source, is written only into an owned
temporary folder, and is never used as a product implementation or installed.
DSP Lab owns compilation/comparison/cleanup; VoxShift owns these source anchors.
"""
import argparse
import json
from pathlib import Path
from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.workspace import audio_workspace
ROOT=Path(__file__).resolve().parents[1]

def section(source,start,end):
    first=source.index(start);last=source.index(end,first)
    return source[first:last]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    frozen=ROOT/'evidence/formant-100/sources/released-parent/src'
    original=(frozen/'VoiceEngine.h').read_text()
    current=(ROOT/'plugins/VoxShift/src/VoiceEngine.h').read_text()
    variants={'current':current}
    fft_start='class FFT {' if 'class FFT {' in current else '// The shared fixed-size plan'
    variants['original_fft']=current.replace(section(current,fft_start,'class Tracker {'),section(original,'class FFT {','class Tracker {'))
    smooth=current
    for line in current.splitlines():
        if 'dsp_lab::runtime::smooth' in line:
            key='formant_+=' if 'formant_=dsp_' in line else 'pitch_+=' if 'pitch_=dsp_' in line else 'mix_+='
            old=next(x for x in original.splitlines() if key in x)
            smooth=smooth.replace(line,old)
    variants['original_smoothing']=smooth
    variants['original_drive']=current.replace(section(current,'    static float saturate(','public:'),section(original,'    static float saturate(','public:'))
    variants['original_dc']=current.replace('float dc=dsp_lab::runtime::dcBlock(driven,s.dcX,s.dcY,dcCoef_);','float dc=driven-s.dcX+dcCoef_*s.dcY;s.dcX=driven;s.dcY=dc;')
    variants['original_dry']=current.replace('float dry=dsp_lab::runtime::exchangeDelay(s.dry,std::size_t(pos_),in[ch]);','float dry=s.dry[pos_];s.dry[pos_]=in[ch];')
    records=[]
    with audio_workspace() as scratch:
        for name,source in variants.items():
            folder=scratch/name;folder.mkdir();(folder/'VoiceEngine.h').write_text(source)
            report=compare_programs(ROOT/'tests/runtime_reuse_probe.cpp',[frozen,get_include()],[folder,get_include()],flags=['-std=c++17','-O2'],timeout=180)
            report['variant']=name;records.append(report)
            print(name,'PASS' if report['equal'] else 'DIFF',report['first_differing_byte'],flush=True)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps({'diagnostic_only':True,'comparisons':records},indent=2)+'\n')

if __name__=='__main__':main()
