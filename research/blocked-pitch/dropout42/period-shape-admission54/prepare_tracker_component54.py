"""Source-text preparation only. Does not import signals, compile or execute tracker."""
from pathlib import Path
import hashlib
import json

REPO=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'confidence-hysteresis04/confidence_release44.cpp'

def identity(path):
    data=Path(path).read_bytes();return dict(path=str(Path(path).relative_to(REPO)),sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))

def main():
    out=HERE/'tracker-component54.cpp';plan=HERE/'TRACKER_COMPONENT_PLAN.json'
    if out.exists() or plan.exists():raise FileExistsError('Fresh source-only tracker outputs required')
    old=OLD.read_text();start=old.index('        const double t=double(n)/rate;');stop=old.index('        const auto previousA=baseline.result().confirmed,previousB=candidate.result().confirmed;',start)
    fragment=old[start:stop];template=(HERE/'tracker_component54.cpp.in').read_text()
    if template.count('/* EXACT_OLD68_SAMPLE_GENERATOR */')!=1:raise ValueError('One exact recipe fragment site required')
    out.write_text(template.replace('/* EXACT_OLD68_SAMPLE_GENERATOR */',fragment.rstrip()))
    row=dict(schema='voxshift-admission54-tracker-component-source-v1',status='source_only_root_review_required_no_compilation_or_tracker_execution',
        generator=identity(__file__),template=identity(HERE/'tracker_component54.cpp.in'),probe=identity(out),
        source_plan=identity(HERE/'source-plan.json'),original_old68_recipe=identity(OLD),
        exact_copied_generator_fragment=dict(start_marker='const double t=double(n)/rate;',stop_marker='const auto previousA=',sha256=hashlib.sha256(fragment.encode()).hexdigest(),bytes=len(fragment)),
        scalar_query_result=identity(REPO/'evidence/blocked-pitch/dropout42/period-shape-query54-units01/result.json'),
        roles=['original','query-added-macro0','period-shape54-on'],FP_modes=['production','contraction-off'],case_count=28,
        old68_preservation='Original Case/Kind/AnalysisFilter definitions included verbatim; selected old generator body copied byte-for-byte, RNG0x12345678 and all draws/reset/invalid events unchanged. 44.1kHz and both original phases only; full68 remains mandatory later.',
        old_case_count=20,new_case_count=8,rate=44100,phases_cycles=[0,.25],
        old_case_frames=52920,new_case_frames=8820,block_metadata=128,tracker_delivery='samplewise, no audio callback CPU claim',
        new_inputs='Use DSP Lab signals.tone with explicit phase, peak1, float64 sum/envelope then one Float32 conversion; declared recipe phases used by every nonzero partial. Write little-endian Float32 owned scratch, hash exact bytes; do not normalize.',
        new_ramp='0 before882; .002*pow(125,(n-882)/2646) through3527; .25 through6173;0 afterward; 440Hz',
        new_partials={'weak220-strong440':[[220,.03],[440,.30]],'absent220-only440':[[440,.30]],'weak80-strong240-below-gate':[[80,.03],[240,.30]]},
        comparisons='Direct fieldwise-bit comparison of every legacy result/evidence/crossing field and all CMNDF lag values on publications against independent original tracker in a separate namespace. No object-padding comparison.',
        macro0_gate='Original and query-added-macro0 complete parsed summaries and complete input/analysis bytes equal, in each FP policy.',
        positive_gate='At least one declared positive has an earlier correct observable-F0 shape route while legacy confirmation is absent; no benefit stops axis.',
        negative_gate='Any new hypothetical Transpose route with invalid authored component period, all-zero complete raw support, or pure-noise source blocks promotion. Current-source silence and noise-contaminated support retained separately from complete support silence.',
        classification='35-cent F0 criterion unchanged. Test all nonzero authored component frequencies present over reported history using prefix support counts; distinguish physically compatible longer integer period from correct observable F0. Random-noise mixtures have only known-component validity, never full-waveform periodicity proof.',
        mode_scope='Engine source included solely for actual Section filter; engine tick/render not run. Hypothetical Transpose route equals shape availability with legacy confirmation absent. Quantize/Robot/actual render precedence remain later complete-engine controls.',
        witness_retention='First eight new-route samples per case in chronological order, plus complete counters/rejections/query budgets; no favorable sample selection.',
        per_program_max_query_budget='8 candidate queries per fresh crossing, each 3 passes and up to679pairs at44.1k. Observer repeats const queries for rejection accounting; no CPU estimate or callback claim.',
        runtime_shared_policy='Exact reviewed patch only in isolated DSP Lab source copy, no local consumer fallback, runtime pin/default untouched; immutable published pin required for maintained integration.',
        execution_scope='NOT AUTHORIZED YET: root must review concrete runner/plan before compile or tracker-grid execution. DSP Lab audio_workspace/run_case; core0; explicit bounds and input/source/compiler/binary hashes; retain failures and clean owned scratch.')
    plan.write_text(json.dumps(row,indent=2)+'\n')
    print(json.dumps(dict(probe=identity(out),plan=identity(plan))))

if __name__=='__main__':main()
