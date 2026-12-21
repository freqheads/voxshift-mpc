#!/usr/bin/env python3
"""Scalar publication of retained gain evidence; all prior bytes stay local."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];E=ROOT/'evidence/parameter-100'
PRIVATE=Path('/private/tmp/voxshift-p100-models/agent027-private-attempt002')
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def scalarformat(v):
    if isinstance(v,float):return float(format(v,'.10g'))
    if isinstance(v,list):return [scalarformat(x) for x in v]
    if isinstance(v,dict):return {k:scalarformat(x) for k,x in v.items()}
    return v
def levels(v):
    x={}
    for k in ('frames','window_frames'): 
        if k in v:x[k]=v[k]
    for k in ('peak_per_channel','rms_per_channel','dc_per_channel','at_or_above_unit_samples'):
        if k in v:
            if v[k][0]!=v[k][1]:raise ValueError('Stereo channels differ; scalar publication requires both')
            x[k.removesuffix('_per_channel').removesuffix('_samples')]=v[k][0]
    x['stereo_channels_exactly_equal']=True
    return x

def main():
    draft=E/'agent027-compact-report.json';draftscript=E/'agent027_compact.py'
    if draft.exists():draft.rename(PRIVATE/'agent027-first-compact-report-retained.json')
    if draftscript.exists():draftscript.rename(PRIVATE/'agent027-first-compact-driver-retained.py')
    source=PRIVATE/'agent027-first-compact-report-retained.json';v=json.loads(source.read_text())
    codes={};counterkeys=None
    for variant,data in v['variants'].items():
        for r in data['rows']:
            alternatives=[]
            for g in r.pop('all_alternative_grid_rows'):
                if g[1] not in codes:codes[g[1]]=len(codes)
                alternatives.append([g[0],codes[g[1]],g[2],g[3],g[4]])
            r.pop('all_alternative_grid_columns');r['all_YIN_alternative_grids']=alternatives
            r['raw_levels']={k:levels(x) for k,x in r['raw_levels'].items()}
            r['fixed_grid_shape_diagnostics']=[[x[k] for k in ('frequency_hz','relative_to_expected','shift_st',
                'profiled_level_offset_db','fit_rms_db','near_minimum_width_st','harmonic_count')] for x in r['fixed_grid_shape_diagnostics']]
            c=r.pop('raw_counter_whitelist')
            if counterkeys is None:counterkeys=list(c)
            r['counter_values']=[c[k] for k in counterkeys]
            r['controls_Pitch_Formant']=[r['controls']['Pitch'],r['controls']['Formant']];r.pop('controls')
            r.pop('expected_P');r.pop('expected_F')
            ref=r.get('exact_input_controls_baseline_LAB_metadata_comparison')
            if ref:
                ref['reference_full_raw']=levels(ref['reference_full_raw'])
            if variant=='uncompensated':
                r.pop('counter_values')
                r['counter_values_reuse_energy_except_pulse_gain']={'minimumPulseGain':[1,1],'maximumPulseGain':[1,1]}
                ref=r.get('exact_input_controls_baseline_LAB_metadata_comparison')
                if ref:
                    ref.pop('reference_full_raw');ref.pop('reference_steady_rms');ref.pop('r2_broad_steady_rms')
    v['publication_tables']={'all_YIN_alternative_grids_columns':['frequency_hz','status_code','primitive_supported','fundamental_prominent','index_gcd'],
        'alternative_status_codes':codes,'counter_columns':counterkeys,
        'fixed_grid_shape_columns':['frequency_hz','relative_to_expected','shift_st','profiled_level_db','fit_rms_db','near_min_width_st','harmonic_count'],
        'constant_controls':{'Output':0,'Link':0,'Mode':0,'Drive':0,'Mix':100,'Bypass':0},
        'raw_levels':'Single values apply independently to both channels, verified exactly equal; no normalization.'}
    v['publication_driver_sha256']=digest(__file__)
    v['prior_scalar_draft_sha256']=digest(source)
    v['public_float_serialization']='10 significant decimal digits; complete original float values retained in the private full report and original feature files. No audio altered.'
    target=E/'agent027-summary.json'
    if target.exists():raise FileExistsError(target)
    target.write_text(json.dumps(scalarformat(v),separators=(',',':'),allow_nan=False)+'\n')
    print(json.dumps({'report':str(target),'sha256':digest(target),'bytes':target.stat().st_size,
        'total_agent027_public_bytes':sum(p.stat().st_size for p in E.glob('agent027*') if p.is_file())}),flush=True)
if __name__=='__main__':main()
