#!/usr/bin/env python3
"""Publish the r5 pilot scalar whitelist; preserve the full analytic draft locally."""
import hashlib
import json
from pathlib import Path
import shutil

E=Path(__file__).resolve().parent
RUN=Path('/private/tmp/voxshift-p100-runs/agent061-c010-r5-modes-link-001')
TARGET=E/'agent061-report.json'
DRAFT=RUN/'agent061-full-scalar-draft.json'
EXPECTED='5f68dc678b8f6b6ac4aa3ab7d6eb419c037de5230008119de4c470d9e34303d2'
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def family(f):
    return {k:f[k] for k in ['status','hz','error_cents_where_supported','original20cent_screen','supported_alternatives_hz']}
def level(x):return {k:x[k] for k in ['peak_per_channel','rms_per_channel','dc_per_channel','at_or_above_unit_samples']}
def shape(x):
    hz=x['family']['hz']
    return [{k:s[k] for k in ['grid_hz','shift_st','fit_rms_db','profiled_level_offset_db','near_minimum_width_st','harmonic_count']}
       for s in x['target_independent_grid_shapes'] if s['grid_hz']==hz]
def main():
    if digest(TARGET)!=EXPECTED or DRAFT.exists():raise ValueError('Exact unmodified analytic draft required once')
    shutil.copy2(TARGET,DRAFT)
    draft=json.loads(TARGET.read_text());report={k:v for k,v in draft.items() if k!='rows'}
    rows=[]
    for old in draft['rows']:
        row={k:old[k] for k in ['index','id','controls','export_query_PCM_equal','all_declared_engineering_and_readback_checks_pass',
           'engineering_failures','pair_result_sha256','full_counter_features_sha256','raw_full_levels','literal_preroll_peak','last4800_peak','clock_components']}
        row['counter_scalars']={k:v for k,v in old['counters'].items() if k not in ['samples','sourceTicks','inputClock','sourceClock','grainContributions','minimumRead','maximumRead','readRequests']}
        row['source_clock']=[old['counters'][k] for k in ['samples','sourceTicks','inputClock','sourceClock']]
        row['source_clock_order']='samples,sourceTicks,inputClock,sourceClock'
        row['read_range']=[old['counters'][k] for k in ['minimumRead','maximumRead']]
        row['reference']=old.get('retained_exact_control_reference')
        if 'fresh_impulse_delay_per_channel' in old:row['fresh_impulse_delay_per_channel']=old['fresh_impulse_delay_per_channel']
        row['windows']=[]
        for w in old['views']:
            raw=w['views']['raw'];fixed=w['views']['fixed_neutral_time']
            compact={'index':w['index'],'source_frames':w['source_window'],'source_family':family(w['independent_source']),
               'separate_mode_witness_hz':w['separate_mode_witness_hz'],
               'native_raw_family':family(raw['family']),'native_fixed_family':family(fixed['family']),
               'native_fixed_levels':level(fixed['levels']),
               'native_shape_at_independently_supported_fundamental':shape(fixed)}
            if 'retained_reference' in fixed:
                ref=fixed['retained_reference'];diag=fixed['raw_and_common_offset_band_diagnostics']
                compact.update(reference_raw_family=family(raw['retained_reference']['family']),reference_fixed_family=family(ref['family']),
                   reference_fixed_levels=level(ref['levels']),reference_shape_at_independently_supported_fundamental=shape(ref),
                   candidate_minus_reference_cents_where_supported=fixed['candidate_minus_reference_cents_where_supported'],
                   band_level_diagnostics={k:diag[k] for k in ['active_band_channel_cells','candidate_only_active_band_channel_cells','absolute_band_rms_error_db','shape_only_profiled_level_offset_db','shape_only_rms_error_db','rms_level_delta_db_per_channel']})
            row['windows'].append(compact)
        rows.append(row)
    report.update(rows=rows,full_local_scalar_draft={'path':str(DRAFT),'sha256':digest(DRAFT)},
       publishing_adapter_sha256=digest(__file__),
       scalar_whitelist_scope='Raw and fixed families retained here; every alternate grid/shape and raw level/band curve remains in the hash-bound full local draft/diagnostics. Shape scalar chooses only the independently adjudicated family, never the intended target.',
       audio_gate_was_not_changed_by_publishing=True)
    TARGET.write_text(json.dumps(report,separators=(',',':'),allow_nan=False)+'\n')
    print(json.dumps({'summary':str(TARGET),'sha256':digest(TARGET),'bytes':TARGET.stat().st_size,'draft_sha256':digest(DRAFT)}))
if __name__=='__main__':main()
