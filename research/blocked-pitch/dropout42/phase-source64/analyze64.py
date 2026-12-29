"""Read-only concise scalar extraction from the sealed attribution64 result.

No recording, host, listening key or deleted scratch is reopened. Descriptive
continuity differences and harmonic projections are not auditory pass gates.
"""
from pathlib import Path
import argparse,json,sys
from dsp_lab.provenance import sha256,write_json

ROOT=Path(__file__).resolve().parents[4];OWN=ROOT/'evidence/blocked-pitch/dropout42'
RESULT=OWN/'phase-source64-attribution-run01/result.json'
RESULT_SHA='22345bccaface20ce85e5af9d7aad193e448551a8aa5ed36ce9992b4149fc6f6'


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('Use -I -B')
    if sha256(RESULT)!=RESULT_SHA:raise ValueError('Sealed64 result changed')
    result=json.loads(RESULT.read_text())
    if not result['all_structural_checks_passed']or result['failures']or not result['owned_workspace_removed']:raise ValueError('Completed clean structural result required')
    out=args.output.resolve()
    if not out.is_relative_to(OWN)or out.exists():raise ValueError('Fresh owned scalar output required')
    out.mkdir();natural=[];synthetic=[]
    for case in result['cases']:
        baseline=case['roles']['00'];roles={}
        for role,state in case['roles'].items():
            continuity={}
            for width,stems in state['continuity'].items():
                continuity[width]={}
                for stem,channels in stems.items():
                    value=channels['pooled'];old=baseline['continuity'][width][stem]['pooled']
                    continuity[width][stem]=dict(count=value['count'],p99_db=value['p99'],maximum_db=value['maximum'],
                        delta_p99_db=value['p99']-old['p99'],delta_maximum_db=value['maximum']-old['maximum'])
            roles[role]=dict(continuity_pooled=continuity,birth_phase_observability=state['birth_phase_observability'],
                source_clock_recurrence_passed=state['clocks']['recurrence_passed'],
                source_clock_path_counts=state['clocks']['path_counts'],safety=state['safety'])
        gate=baseline['gate_reasons'];per_reason={name:{key:value[key]for key in ('body_frames','body_seconds','source_energy_share_of_body_pooled')}for name,value in gate['per_reason'].items()}
        natural.append(dict(id=case['id'],roles=roles,birth_intervention_observability=case['birth_intervention_observability'],
            raw_gate_accounting=dict(body_frames=gate['body_frames'],per_reason=per_reason,
                no_activity_cutoff=True,not_ground_truth_voicing_or_error_rate=True)))
    for case in result['synthetic']:
        roles={}
        for role,state in case['roles'].items():
            spectra=case['output_harmonics'][role]
            roles[role]=dict(source_F0=state['source_F0'],channels={ch:dict(
                raw_FFT_peaks=value['raw_FFT_peaks'],first_six_complex_harmonics=value['complex_peak_harmonics'][:6],
                support=[value['start'],value['stop']],unfitted=True)for ch,value in spectra.items()})
        synthetic.append(dict(id=case['id'],roles=roles))
    report=dict(schema='voxshift-phase-source64-concise-scalar-analysis-v1',source=dict(path=str(RESULT),sha256=RESULT_SHA),
        recipe=dict(path=str(Path(__file__).resolve()),sha256=sha256(__file__)),natural=natural,synthetic=synthetic,
        checks=len(result['checks']),failures=len(result['failures']),builds=len(result['builds']),captures=result['captures_completed'],
        interpretation=['Structural isolation and known110Hz intent passed for this fixed cohort',
            'Natural continuity tails are mixed/worse; no universal sonic or pulse-fix inference',
            'Observed birth offsets are not exact qualified/fallback counts',
            'Unconfirmed is not relabeled silence, low pitch or tracking error',
            'No listening, CPU/deadline, ARM/device or release qualification'],
        no_audio_or_key_access=True,no_new_render=True)
    write_json(out/'result.json',report);print(json.dumps(dict(path=str(out/'result.json'),sha256=sha256(out/'result.json'))))


if __name__=='__main__':main()
