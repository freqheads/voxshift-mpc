"""Prepare the minimal released-entry production proposal, without live edits."""
from pathlib import Path
import difflib
import hashlib
import json

REPO=Path(__file__).resolve().parents[3]
LIVE=REPO/'plugins/VoxShift/src/LowLatencyVoiceEngine.h'
HERE=Path(__file__).resolve().parent/'production-released-entry56'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def ident(path):
    p=Path(path);return dict(path=str(p.relative_to(REPO)),sha256=sha(p),bytes=p.stat().st_size)

def main():
    if HERE.exists():raise FileExistsError('Fresh production proposal directory required')
    old=LIVE.read_text()
    first='    bool captureCycle(double P,double F)noexcept{\n'
    second='        previous_=current_;current_=next;blendPosition_=0;\n'
    if old.count(first)!=1 or old.count(second)!=1:raise ValueError('Unique live capture/commit source sites required')
    if 'pitchHighpass_=section(rate_,70.,true);pitchLowpass_=section(rate_,std::min(15000.,rate_*.475),false);' not in old:raise ValueError('Preserve the current70/15 analysis-only source')
    new=old.replace(first,first+'        // Fully released tables must not become an audible re-entry source.\n'
        +'        // A partial release keeps its existing crossfade into the new cycle.\n'
        +'        const bool fullyReleasedEntry=!cycleValid_&&voicedWeight_==0.;\n',1)
    new=new.replace(second,'        previous_=fullyReleasedEntry?next:current_;current_=next;blendPosition_=0;\n',1)
    (HERE/'src').mkdir(parents=True);(HERE/'baseline').mkdir()
    (HERE/'baseline/LowLatencyVoiceEngine.h').write_text(old);(HERE/'src/LowLatencyVoiceEngine.h').write_text(new)
    patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/plugins/VoxShift/src/LowLatencyVoiceEngine.h',tofile='b/plugins/VoxShift/src/LowLatencyVoiceEngine.h'))
    (HERE/'released-entry.patch').write_text(patch)
    result=dict(schema='voxshift-production-released-entry56-source-v1',status='minimal_header_prepared_tests_pending_no_compile_or_execution',
        generator=ident(__file__),live_baseline=ident(LIVE),baseline_copy=ident(HERE/'baseline/LowLatencyVoiceEngine.h'),candidate=ident(HERE/'src/LowLatencyVoiceEngine.h'),patch=ident(HERE/'released-entry.patch'),
        edited_sites=2,production_test_macro_added=False,unchanged_live_source=sha(LIVE)==hashlib.sha256(old.encode()).hexdigest(),
        historical_evidence='released53 original80/10 full04/06 retained59fully-released/171partial entries; not qualification of this70/15 current-source combination',
        scope='Only source-generation selection on exactly fully released capture entry. Existing gain/phase/capture/heap/delay/analysis/control state and all partial releases remain unchanged.',
        no_live_Git_build_audio_or_device_action=True)
    (HERE/'source-plan.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

if __name__=='__main__':main()
