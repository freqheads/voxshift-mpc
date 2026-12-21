#!/usr/bin/env python3
"""Render the actual plugin's values through its skin and build an asset-motion preview."""
import argparse
import json
from os.path import relpath
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote

import numpy as np
from dsp_lab.provenance import sha256

ROOT=Path(__file__).resolve().parents[2]
PROJECT=ROOT/'plugins/VoxShift'
sys.path.insert(0,str(ROOT/'comparison'))
from candidate_host import DEFAULTS, render
from run import CANDIDATE


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin',type=Path,default=CANDIDATE,help='Compiled native plugin to query')
    parser.add_argument('--host',type=Path,default=ROOT/'.sdk-tools/host_sim',help='Existing SDK host simulator')
    parser.add_argument('--out',type=Path,default=PROJECT/'build/concept-preview',help='Preview output directory')
    parser.add_argument('--reuse-snapshots',type=Path,help='Reuse a retained native snapshot report without rendering audio')
    parser.add_argument('--snapshots-sha256',help='Required exact report digest with --reuse-snapshots')
    args=parser.parse_args()
    if bool(args.reuse_snapshots) != bool(args.snapshots_sha256):
        parser.error('--reuse-snapshots and --snapshots-sha256 must be supplied together')
    snapshots={}
    if args.reuse_snapshots:
        if sha256(args.reuse_snapshots) != args.snapshots_sha256:
            raise ValueError('Retained snapshot report hash differs')
        snapshots=json.loads(args.reuse_snapshots.read_text())
        if set(snapshots) != {'neutral','deep-house','robot','bypass'}:
            raise ValueError('Expected all four retained native snapshot contexts')
        if any(snapshot['plugin_sha256'] != sha256(args.plugin) for snapshot in snapshots.values()):
            raise ValueError('Retained snapshots belong to another compiled plugin')
    out=args.out;out.mkdir(parents=True,exist_ok=True)
    description=json.loads(subprocess.check_output([str(args.host.resolve()),str(args.plugin.resolve()),'describe'],text=True))
    layout=json.loads((PROJECT/'skins/concept-layout.json').read_text())
    metadata=json.loads((PROJECT/'build/params.json').read_text())
    t=np.arange(96000)/48000
    envelope=np.where(np.mod(t,.5)<.30,1,.05)
    source=np.column_stack([.45*np.sin(2*np.pi*220*t)*envelope,
                            .17*np.sin(2*np.pi*330*t)*envelope]).astype('float32')
    for name,index,overrides in [('neutral',0,{}),('deep-house',1,{}),('robot',5,{}),('bypass',1,{'Bypass':1})]:
        controls=dict(zip(DEFAULTS,description['programs'][index]['values']))
        controls.update(overrides)
        if args.reuse_snapshots:
            snapshot=snapshots[name]
            if snapshot['settings'] != controls:
                raise ValueError('Retained snapshot control context differs: '+name)
        else:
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
    template=template.replace('../../skins/',quote(Path(relpath(PROJECT/'skins',out)).as_posix(),safe='/')+'/')
    template=template.replace('../../../../mpc-skin/fonts/',quote(Path(relpath(ROOT/'mpc-skin/fonts',out)).as_posix(),safe='/')+'/')
    template=template.replace('__LAYOUT__',json.dumps(layout)).replace('__PLUGIN__',json.dumps(description))
    template=template.replace('__CAPTURE__',json.dumps(snapshots['deep-house']))
    (out/'index.html').write_text(template)
    (out/'preview-provenance.json').write_text(json.dumps({'plugin_sha256':sha256(args.plugin),
        'layout_sha256':sha256(PROJECT/'skins/concept-layout.json'),
        'snapshot_source_sha256':args.snapshots_sha256,'audio_rendered':not bool(args.reuse_snapshots)},indent=2)+'\n')
    print('Concept preview: '+str(out/'index.html'))


if __name__=='__main__':main()
