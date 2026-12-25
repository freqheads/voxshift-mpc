from pathlib import Path
import importlib.util,sys,json
from dsp_lab.provenance import write_json
root=Path('/private/tmp/voxshift-cold-stage-diagnostic');p=json.loads((root/'plan-device01.json').read_text())
s=importlib.util.spec_from_file_location('core_handler_existing_remote',p['remote_adapter']['path']);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
r=m.remote_class(Path(p['sdk_snapshot']))(p['host']);result={}
try:
 code,raw,err=r.run('head -c 4 /usr/bin/az01-coredump',timeout=30);result['prefix']={'status':code,'hex':raw.hex(),'stderr':err}
 if raw.startswith(b'#!'):
  code,out,err=r.text('sed -n '+"'1,180p'"+' /usr/bin/az01-coredump',timeout=30);result['script']={'status':code,'text':out,'stderr':err}
finally:r.close()
write_json(root/'failure-core-handler01.json',result)
print(json.dumps(result,indent=2))
