#!/usr/bin/env python3
"""Generate the functional MPC skin, preserving duplicate overlay JSON keys."""
import json
import shutil
from pathlib import Path
import subprocess
import sys

project = Path(__file__).resolve().parents[1]
root = project.parents[1]
sys.path.insert(0, str(root / 'tools'))
import gen_ui as ui

skin = project / 'skins'
subprocess.run([sys.executable, str(root/'tools/gen_ui.py'),
    '--params', str(project/'skin-params.json'), '--ui', str(project/'ui.json'),
    '--out', str(skin), '--assets-dir', str(project/'assets'),
    '--kit-cache', str(project/'build')], check=True)

def get(obj, key):
    return next(v for k, v in obj if k == key)

path = skin/'TUI.json'
data = json.loads(path.read_text(), object_pairs_hook=ui.Obj)
page = get(get(data, 'pageData'), 'tabs')[0]
definition = get(page, 'componentDefinition')
children = get(definition, 'componentsData')
binding = [('Data', 'Parameter 0')]
children.insert(0, ui.entry('VoxShift title','Label',
    ui.label_data('Text','ffffffff',60,'left','VoxShift',weight='SemiBold'),
    '30 16 560 76','No','Show','Always',remap=binding))
children.insert(1, ui.entry('Vocal transformer','Label',
    ui.label_data('Text','ffb8b8c0',25,'left','VOCAL TRANSFORMER'),
    '34 96 560 40','No','Show','Always',remap=binding))
# FilmStrip with one frame scales the original logo at runtime without changing
# its pixels or using a regular image's native-pixel drawing behavior.
children.insert(2, ui.entry('FreqHeads brand','Image',
    ui.obj(('version',2),('imageType','FilmStrip'),('colour','0'),
           ('image','freqheads-logo.png'),('numFrames',1),('handleName','Data')),
    '876 24 370 120','No','Show','Always',remap=binding))
path.write_text(ui.dump_json(data)+'\n')
shutil.copyfile(project/'assets/freqheads-logo.png',skin/'freqheads-logo.png')
print('Generated branded VoxShift skin with eight live parameter controls.')

