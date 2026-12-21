#!/usr/bin/env python3
"""Render the actual plugin's values through its skin and build an asset-motion preview."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
PROJECT=ROOT/'plugins/VoxShift'
sys.path.insert(0,str(ROOT/'comparison'))
from candidate_host import DEFAULTS, render
from run import CANDIDATE


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin',type=Path,default=CANDIDATE,help='Compiled native plugin to query')
    parser.add_argument('--host',type=Path,default=ROOT/'.sdk-tools/host_sim',help='Existing SDK host simulator')
    args=parser.parse_args()
    out=PROJECT/'build/concept-preview';out.mkdir(parents=True,exist_ok=True)
    description=json.loads(subprocess.check_output([str(args.host.resolve()),str(args.plugin.resolve()),'describe'],text=True))
    layout=json.loads((PROJECT/'skins/concept-layout.json').read_text())
    metadata=json.loads((PROJECT/'build/params.json').read_text())
    t=np.arange(96000)/48000
    envelope=np.where(np.mod(t,.5)<.30,1,.05)
    source=np.column_stack([.45*np.sin(2*np.pi*220*t)*envelope,
                            .17*np.sin(2*np.pi*330*t)*envelope]).astype('float32')
    snapshots={}
    for name,index,overrides in [('neutral',0,{}),('deep-house',1,{}),('robot',5,{}),('bypass',1,{'Bypass':1})]:
        controls=dict(zip(DEFAULTS,description['programs'][index]['values']))
        controls.update(overrides)
        _,snapshot=render(args.plugin.resolve(),source,48000,128,controls,program=index,telemetry=True)
        snapshots[name]=snapshot
        params=json.loads(json.dumps(metadata))
        for value,parameter in zip(snapshot['ui_snapshot'],params['params']):
            parameter.update(default=value['normalized'],display=value['display'],label=value['unit'])
        destination=out/name;destination.mkdir(exist_ok=True)
        (destination/'params.json').write_text(json.dumps(params,indent=2)+'\n')
        subprocess.run([sys.executable,ROOT/'mpc-skin/scripts/preview_ui.py',PROJECT,'--params',destination/'params.json',
                        '--out',destination],check=True)
    (out/'native-snapshots.json').write_text(json.dumps(snapshots,indent=2)+'\n')
    template=(ROOT/'mpc-skin/scripts/skin_preview.html').read_text()
    template=template.replace('__LAYOUT__',json.dumps(layout)).replace('__PLUGIN__',json.dumps(description))
    template=template.replace('__CAPTURE__',json.dumps(snapshots['deep-house']))
    (out/'index.html').write_text(template)
    print('Concept preview: '+str(out/'index.html'))


if __name__=='__main__':main()
