"""Analyze retained causal future55 scalars only; no audio or key access."""
from pathlib import Path
import json,math
from dsp_lab.provenance import sha256,write_json

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
SOURCE=REPO/'evidence/blocked-pitch/dropout42/source-future55-run01/result.json'
OUTPUT=REPO/'evidence/blocked-pitch/dropout42/source-future55-analysis01'


def main():
    run=json.loads(SOURCE.read_text())
    if run['status']!='single_natural04_causal_future_observation_and_exploratory_scores_complete' or not run['owned_workspace_removed']:
        raise ValueError('Require the completed once-run causal result with cleanup')
    rows=[]
    for record in run['records']:
        if record['header']['horizon']!=32:continue
        if not (record['valid'] and record['future_training_prefix_exact'] and record['anchor_frozen_predictions_exact']):
            raise ValueError('Causal observer guard failed')
        for channel in record['channels']:
            zero=channel['zero_shift'];chosen=channel['selected']
            rows.append(dict(anchor_frame=int(record['header']['anchor_frame']),channel=channel['channel'],
                shift_input_samples=chosen['shift_input_samples'],zero_shift_gain=zero['gain'],selected_gain=chosen['gain'],
                zero_unclipped_training_gain=zero['unclipped_gain'],
                zero_shift_train_rms=zero['train_rms'],selected_train_rms=chosen['train_rms'],
                training_error_change_percent=100.*(chosen['train_rms']/zero['train_rms']-1.),
                zero_shift_holdout_rms=zero['holdout_rms'],selected_holdout_rms=chosen['holdout_rms'],
                heldout_error_change_percent=100.*(chosen['holdout_rms']/zero['holdout_rms']-1.),
                zero_shift_unit_gain_holdout_rms=zero['unit_gain_holdout_rms'],
                selected_shift_unit_gain_holdout_rms=chosen['unit_gain_holdout_rms'],
                source_train_rms=math.sqrt(channel['source_train_energy']/16.),
                source_holdout_rms=math.sqrt(channel['source_holdout_energy']/16.),
                selected_gain_at_bound=chosen['gain_at_bound'],selection_uses_holdout=channel['selection_uses_holdout']))
    if len(rows)!=6:raise ValueError('Require all three original anchors and both channels')
    result=dict(schema='voxshift-source-future55-retained-scalar-analysis-v1',status='complete_scalar_analysis_only',
        source=dict(path=str(SOURCE),sha256=sha256(SOURCE)),recipe=dict(path=str(Path(__file__).resolve()),sha256=sha256(__file__)),
        rows=rows,complete_render_unchanged=True,all_original_observations_retained=True,
        runtime_calibration_decision='Reject broad33-shift plus positive-gain runtime calibration: mixed future generalization and entry failure; no DSP implementation justified by this diagnostic',
        limits=['Three fixed birth anchors in one natural vocal, no pitch ground truth or broad quality cohort.',
            'Future1..16 training and17..32 holdout are causal/non-overlapping with source-array construction, but16-sample fitting can be ill-conditioned.',
            'Frozen anchor source models, blend weight, global seed and captured rates are not actual later engine output.',
            'The17922 peak occurs on the anchor itself; a correction first calibrated16samples later cannot causally repair that same sample.',
            'Source prediction/residual errors and target-envelope energy expansion are separate mechanisms; this experiment changes neither.',
            'No reference fidelity, listening, callback/CPU, MPC, default or release acceptance.'])
    OUTPUT.mkdir(exist_ok=False);write_json(OUTPUT/'result.json',result)
    print(json.dumps(dict(path=str(OUTPUT/'result.json'),sha256=sha256(OUTPUT/'result.json'),rows=len(rows))))


if __name__=='__main__':main()
