from pathlib import Path
import importlib.util,sys,json
from dsp_lab.provenance import write_json
root=Path('/private/tmp/voxshift-cold-stage-diagnostic');p=json.loads((root/'plan-device01.json').read_text())
s=importlib.util.spec_from_file_location('core_policy_existing_remote',p['remote_adapter']['path']);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
r=m.remote_class(Path(p['sdk_snapshot']))(p['host']);result={}
try:
 for key,command in [('working_directory','pwd'),('core_pattern','cat /proc/sys/kernel/core_pattern'),('core_size_limit','ulimit -c')]:
  code,out,err=r.text(command,timeout=30);result[key]={'status':code,'stdout':out,'stderr':err}
finally:r.close()
write_json(root/'failure-core-policy01.json',result);print(json.dumps(result,indent=2))
