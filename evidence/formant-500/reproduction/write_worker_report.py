"""Serialize one completed F500 development result; never renders audio.

Run with the assigned T005..T084 identifier. Reads that retained run's summary,
build, independent readback and disposal record. Writes one new agentNNN JSON
report; an existing report is an error. Metrics/deltas remain in dB and retain
their original unfitted raw/fixed-neutral-offset semantics. DSP Lab owns JSON
and hashing; this script only selects the F500-specific reporting fields.
"""
import argparse
import json
from pathlib import Path
import re

from dsp_lab.provenance import sha256, write_json


def report(identifier):
    if not re.fullmatch(r'T\d{3}', identifier) or not 5 <= int(identifier[1:]) <= 84:
        raise ValueError('Require assigned T005..T084 configuration')
    root = Path('/private/tmp/voxshift-f500-runs')/identifier
    read = lambda name: json.loads((root/name).read_text())
    summary, verified, retention = (read(name) for name in
        ('summary.json', 'readback.json', 'audio-retention.json'))
    if (summary['candidate']['candidate_id'] != identifier
            or summary['status'] != 'measured_development'
            or not summary['rankable'] or len(summary['rows']) != 210
            or summary['case_count'] != 210 or summary['primary_case_count'] != 132
            or verified['case_count'] != 210 or verified['calibration_case_count'] != 4
            or verified['all_metrics_equal'] is not True
            or retention['status'] != 'verified_then_disposed'):
        raise ValueError('Completed 210-case independent verification required')
    natural = {view: {comparator: summary['aggregate']['shifted'][view]
                    ['vs_'+comparator]['natural']
                    for comparator in ('original', 'B088', 'S003')}
               for view in ('raw', 'fixed_delay')}
    worst = max(row['change_db'] for comparator in ('original', 'B088')
                for row in natural['fixed_delay'][comparator]
                ['worst_metric_regressions'].values())
    return {
        'candidate_id': identifier, 'status': summary['status'],
        'case_count': 210, 'calibration_case_count': 4, 'primary_case_count': 132,
        'score_db': summary['score_db'], 'dR_db': summary['dR_db'],
        'dS_db': summary['dS_db'],
        'development_eligible': summary['development_eligible'],
        'natural_shifted': natural,
        'worst_natural_shifted_component_vs_original_and_B088_db': worst,
        'artifacts': {name: {'path': str(root/name), 'sha256': sha256(root/name)}
                      for name in ('summary.json', 'build.json', 'readback.json',
                                   'frozen.json', 'audio-retention.json')},
        'candidate_sha256': summary['candidate_sha256'],
        'audio_retention': retention,
        'conclusion': 'Development only; no identity, listening, release or hardware verdict.',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('identifier')
    args = parser.parse_args()
    result = report(args.identifier)
    output = Path(__file__).resolve().parents[1]/('agent'+args.identifier[1:]+'-report.json')
    if output.exists():
        raise FileExistsError(output)
    write_json(output, result)
    print(args.identifier, result['score_db'], output, sha256(output))
