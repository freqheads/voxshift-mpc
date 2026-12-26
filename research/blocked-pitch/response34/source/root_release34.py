"""Release the reviewed VoxShift-specific native response recipe, once.

This changes only local execution metadata. It does not authorize a device
action, timing comparison, source change, install, or production promotion.
"""
from pathlib import Path
import hashlib
import json
import time

ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    binding_path = ROOT / 'source-binding34.pending.json'
    receipt_path = ROOT / 'root-source-release34.json'
    if receipt_path.exists() or (ROOT / 'freeze34').exists():
        raise FileExistsError('First reviewed execution only; preserve previous attempts')
    original = binding_path.read_bytes()
    binding = json.loads(original)
    if binding['status'] != 'pending_root_review_no_execution':
        raise ValueError('Expected original source-only checkpoint')
    checks = []
    for line in (ROOT / 'source-freeze-sha256.txt').read_text().splitlines():
        expected, relative = line.split('  ', 1)
        checks.append((relative, digest(ROOT / relative) == expected))
    for name, row in binding['files'].items():
        checks.append((name, digest(row['path']) == row['sha256']))
    source = Path(binding['consumer']) / 'plugins/VoxShift/src'
    for name, expected in binding['source14'].items():
        checks.append(('maintained/' + name, digest(source / name) == expected))
    failures = [name for name, passed in checks if not passed]
    if failures:
        raise ValueError('Reviewed identities changed: ' + ', '.join(failures))
    history = ROOT / 'pre-execution-source-only'
    history.mkdir(exist_ok=False)
    (history / binding_path.name).write_bytes(original)
    release = {
        'schema': 'voxshift-blocked34-root-native-response-release-v1',
        'approved': True,
        'reviewed_unix': time.time(),
        'checked_identity_count': len(checks),
        'original_source_freeze_sha256': digest(ROOT / 'source-freeze-sha256.txt'),
        'original_binding_sha256': hashlib.sha256(original).hexdigest(),
        'scope': 'One native prepare and one production-contraction response diagnostic only',
        'prepare_timeout_seconds': 180,
        'response_timeout_seconds': 1800,
        'fixtures_thresholds_and_observers_unchanged': True,
        'native441_controls_required_before_candidate_access': True,
        'audio_transport_cleanup': 'Existing DSP Lab run_case and audio_workspace',
        'no_device_network_install_restart_or_timing': True,
        'no_source_default_or_promotion_changes': True,
        'prior_32_02ms_finding': 'Unresolved; this release supplies no new result',
    }
    receipt_path.write_text(json.dumps(release, indent=2) + '\n')
    binding['status'] = 'root_reviewed_ready_for_explicit_execution'
    binding['root_execution_authorization'] = {
        'path': str(receipt_path), 'sha256': digest(receipt_path)}
    binding_path.write_text(json.dumps(binding, indent=2) + '\n')
    reviewed = ROOT / 'root-reviewed-source-sha256.txt'
    paths = [ROOT / name for name in (
        'response34.py', 'response441_v1.py', 'common_response34.cpp',
        'source-binding34.pending.json', 'root-source-release34.json',
        'root_release34.py')]
    reviewed.write_text(''.join(digest(path) + '  ' + path.name + '\n' for path in paths))
    print(json.dumps({'released': True, 'checks': len(checks),
                      'receipt': str(receipt_path),
                      'reviewed_source_sha256': digest(reviewed)}))


if __name__ == '__main__':
    main()
