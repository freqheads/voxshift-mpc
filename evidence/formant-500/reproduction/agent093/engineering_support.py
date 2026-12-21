"""F500 named inherited-gate baseline policy; no hosting or transport mechanism."""
import copy
import json
import os
from pathlib import Path

from dsp_lab.provenance import sha256


def checked(record):
    path=Path(record['path']).resolve(strict=True)
    if sha256(path)!=record['sha256']: raise ValueError('Frozen engineering artifact changed: '+str(path))
    return path


def bindings():
    declaration=Path(os.environ['VOXSHIFT_F500_BASELINE_BINDINGS']).resolve(strict=True)
    expected=os.environ['VOXSHIFT_F500_BASELINE_BINDINGS_SHA256']
    if sha256(declaration)!=expected: raise ValueError('Engineering baseline binding changed')
    value=json.loads(declaration.read_text())
    if value['schema']!='voxshift-f500-inherited-baselines-v1': raise ValueError('Wrong engineering binding schema')
    return value


def baseline(family):
    value=bindings()
    record=value['families'][family]['report']
    return json.loads(checked(record).read_text())


def historical_abi_plugins():
    report=baseline('abi')
    return {name:{**copy.deepcopy(report['plugins'][name]), 'reused_exact_historical_evidence':True}
            for name in ('original','B088')}


def historical_abi_sources():
    report=baseline('abi')
    return {name:copy.deepcopy(report['source_identity'][name]) for name in ('original','B088')}


def historical_calibration():
    report=baseline('neutral')
    rows=[row for row in report['rows'] if row['id']=='known-source-B088/neutral-calibration']
    if len(rows)!=1 or not rows[0]['pass']: raise ValueError('Missing or failed exact historical neutral calibration')
    return copy.deepcopy(rows[0])


def historical_preservation(runner, probe, mode, audio):
    """Prove the inherited bound by exact bytes, or fail unavailable waveform.

    The old neutral gate disposed B088 samples. A differing hash cannot measure
    its 1e-6 waveform distance. Return unavailable, never fabricate a residual,
    substitute input audio, fit it, or recapture a successful historical case.
    """
    report=baseline('neutral')
    source_hash=runner.signals[probe]
    # Reuse the unchanged plugin-owned little-endian sample digest.
    from hashlib import sha256 as digest
    actual_input=digest(source_hash.astype('<f4').tobytes()).hexdigest()
    if actual_input!=report['provenance']['input_float32_sha256'][probe]:
        raise ValueError('Historical neutral input recipe differs: '+probe)
    identifier=f'capture/known-source-B088/{probe}/{mode}/128/0'
    rows=[r for r in report['rows'] if r['id']==identifier]
    if len(rows)!=1 or rows[0].get('input_sha256')!=actual_input:
        raise ValueError('Missing exact historical neutral capture: '+identifier)
    equal=digest(audio.astype('<f4').tobytes()).hexdigest()==rows[0]['output_sha256']
    return {'comparison_available':equal, 'sample_array_equal':equal, 'byte_equal':equal,
            'different_sample_count':0 if equal else None, 'max_abs_error':0. if equal else None,
            'historical_output_sha256':rows[0]['output_sha256'],
            'historical_audio_retained':False,
            'failure':None if equal else 'missing_historical_audio_for_unequal_output_bound',
            'meaning':'exact byte identity proves the original bound; unequal digest gives no waveform-distance estimate'}
