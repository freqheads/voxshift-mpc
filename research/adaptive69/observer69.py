"""Rate/control-profile/provenance adapter of the const adaptive68 observer.

The 169 expressions, PCM loop, sidecar format and original predicates remain
unchanged. No production instrumentation, compile, renderer or audio runs here.
"""
from pathlib import Path
import json
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'research/adaptive68/observer68.cpp'
BASE_SHA = '5e03c56112dcb587d12b14b45c3d5a5fac8d6f315a1b59108074847733049f6e'
SCHEMA = ROOT/'research/adaptive68/sidecar-schema.json'
HERE = Path(__file__).resolve().parent
OUT = HERE/'observer69.cpp'


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Expected one exact observer68 adapter site: '+repr(old))
    return source.replace(old,new,1)


def build():
    if sha256(BASE) != BASE_SHA:
        raise ValueError('Frozen observer68 changed')
    source = BASE.read_text()
    source = replace_once(source,
        'require(rate==44100&&block==128,"Original natural56 rate44100/block128 required");',
        'require((rate==22050||rate==44100||rate==48000||rate==88200)&&block==128,"Boundary69 declared rate/128 required");')
    source = replace_once(source,
        'require(initial.mode==0&&initial.drive==0.&&initial.mix==1.&&!initial.link&&!initial.bypass,"Original Drive0 full-Mix natural control profile required");',
        'require((initial.mode==0||initial.mode==1||initial.mode==2)&&initial.drive==0.&&initial.mix==1.&&!initial.link&&!initial.bypass,"Boundary69 declared Drive0/wet100/Linkoff/Bypassoff mode profile required");')
    source = replace_once(source,
        'require(initial.pitch==-12.&&initial.formant==-3.,"Original physical Deep House controls required");',
        'require((initial.mode==0&&initial.pitch==-12.&&initial.formant==-3.)||((initial.mode==1||initial.mode==2)&&initial.pitch==0.&&initial.formant==0.),"Boundary69 declared Transpose/Quantize/Robot control profile required");')
    source = replace_once(source,
        r'<<",\"latency_samples\":0,\"timed\":false,\"trace_enabled\":"',
        r'<<",\"range_boundary_selector\":"<<VOXSHIFT_RESEARCH_YIN_RANGE_BOUNDARY<<",\"latency_samples\":0,\"timed\":false,\"trace_enabled\":"')
    source = replace_once(source,
        r'<<",\"analysis_band_hz\":[70,15000],\"minimum_pitch_window_periods\":1',
        r'<<",\"analysis_band_hz\":[70,"<<std::min(15000.,double(rate)*.475)<<"],\"minimum_pitch_window_periods\":1')
    if [line for line in source.splitlines() if line.startswith(' X(')] != [line for line in BASE.read_text().splitlines() if line.startswith(' X(')]:
        raise ValueError('Original169 trace expressions changed')
    return '// Generated rate/provenance adapter by research/adaptive69/observer69.py.\n'+source


def main():
    if OUT.exists():
        raise ValueError('Fresh observer69 source required; preserve existing evidence')
    text = build()
    OUT.write_text(text)
    record = dict(schema='voxshift-adaptive69-observer-source-v2',
        base=dict(path=str(BASE),sha256=BASE_SHA),
        observer=dict(path=str(OUT),sha256=sha256(OUT)),
        generator=dict(path=str(Path(__file__).resolve()),sha256=sha256(__file__)),
        sidecar_schema=dict(path=str(SCHEMA),sha256=sha256(SCHEMA)),
        rates=[22050,44100,48000,88200],block=128,
        original169_expressions_identical=True,original_PCM_tick_line_identical=True,
        changes=['Permit exactly four declared rates at unchanged128-frame callbacks',
                 'Report actual analysis LP=min15000,.475*rate',
                 'Record actual compiled range-boundary selector in metadata',
                 'Permit only original Transpose P-12/F-3 and declared Quantize/Robot P0/F0 profiles'],
        prior_unexecuted_source=str(HERE/'history/rate-source01/manifest.json'),
        no_compile_or_capture=True,no_truth_input=True)
    write_json(HERE/'observer-plan.json',record)
    print(json.dumps(dict(observer_sha256=sha256(OUT),plan_sha256=sha256(HERE/'observer-plan.json'))))


if __name__ == '__main__':
    main()
