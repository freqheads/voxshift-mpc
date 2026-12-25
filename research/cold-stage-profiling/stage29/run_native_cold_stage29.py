"""Thin native-only policy receipt around DSP Lab run_case; root execution only.

The positive outer-exit receipt is finalized only after the actual coordinator
has exited and run_case has closed its owned process workspace.
"""
from pathlib import Path
import argparse
import json
import sys
import time
from dsp_lab.provenance import write_json
from dsp_lab.workspace import run_case
from execute_cold_stage29 import HERE, ident, read_plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--quiet-window', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    plan_path = args.plan.resolve(strict=True)
    value = read_plan(plan_path)
    output = args.output.resolve()
    receipt = HERE / 'process-native-cold-stage29.json'
    log = HERE / 'process-native-cold-stage29.log'
    if (value['target'] != 'native' or value['launch_mode'] != 'unbound' or
            value['quiet_window'] != args.quiet_window):
        raise ValueError('Exact native unbound plan/window required')
    if output.exists() or receipt.exists() or log.exists():
        raise FileExistsError('Fresh native output/receipt/log required; no overwrite')
    command = [sys.executable, str(HERE / 'execute_cold_stage29.py'), 'run', '--plan', str(plan_path),
               '--quiet-window', args.quiet_window, '--output', str(output)]
    row = {
        'schema': 'voxshift-cold-stage29-native-coordinator-exit-v1',
        'status': 'running', 'runner': ident(Path(__file__)), 'coordinator': value['cohort_bindings']['driver'],
        'source_manifest': value['cohort_bindings']['preparation_manifest'],
        'source_binding': value['cohort_bindings']['source_binding'], 'plan': ident(plan_path),
        'declared_argv': command, 'argv': None, 'returncode': None, 'summary': None,
        'log': None, 'started_unix': time.time(),
    }
    write_json(receipt, row)
    try:
        with log.open('w') as stream:
            result = run_case(command, stdout=stream, stderr=stream)
        row.update(status='exited', argv=list(result.args), returncode=result.returncode)
    except BaseException as error:
        row.update(status='failed-before-return', error=repr(error))
        raise
    finally:
        row['ended_unix'] = time.time()
        if log.is_file():
            row['log'] = ident(log)
        summary = output / 'summary.json'
        if summary.is_file():
            row['summary'] = ident(summary)
        write_json(receipt, row)
    print(receipt)
    if row['returncode'] != 0:
        raise SystemExit(row['returncode'] if row['returncode'] > 0 else 1)


if __name__ == '__main__':
    main()
