"""F500 audit revision2: retain and identify macOS source archive metadata.

The original, now-sealed audit remains unchanged. This evidence-only adapter
adds strict AppleDouble member handling; compiled source equality is unchanged.
It never grants private access and creates no capture or plugin build.
"""
import sys
sys.dont_write_bytecode = True

import importlib.util
from pathlib import Path
import struct
import tarfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('agent094_original_audit', HERE / 'audit_public_freeze.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
from dsp_lab.provenance import sha256, write_json

METADATA = Path('/private/tmp/voxshift-f500-agent094-archive-metadata-v1')


def archive_equal(artifact, expected, prefix=''):
    archive = audit.common.checked_file(artifact)
    metadata_records = []
    with tarfile.open(archive) as source:
        rows = [m for m in source.getmembers() if m.isfile()]
        names = [m.name for m in rows]
        if len(set(names)) != len(names):
            raise ValueError('Duplicate source archive members: ' + str(archive))
        ordinary = {}
        for member in rows:
            name = member.name
            if '__pycache__' in Path(name).parts or name.endswith('.pyc'):
                continue
            if not Path(name).name.startswith('._'):
                ordinary[name] = member
                continue
            payload = source.extractfile(member).read()
            if len(payload) < 26 or payload[:8] != bytes.fromhex('0005160700020000'):
                raise ValueError('Unexpected extra archive member is not AppleDouble metadata: ' + name)
            count = struct.unpack('>H', payload[24:26])[0]
            if len(payload) < 26 + 12*count:
                raise ValueError('Truncated AppleDouble metadata entry table: ' + name)
            sections = []
            for index in range(count):
                identifier, offset, size = struct.unpack('>III', payload[26+12*index:38+12*index])
                if offset < 26+12*count or offset+size > len(payload):
                    raise ValueError('AppleDouble metadata bounds differ: ' + name)
                sections.append({'entry_id': identifier, 'offset': offset, 'size': size})
            counterpart = str(Path(name).with_name(Path(name).name[2:]))
            if counterpart not in {m.name.rstrip('/') for m in source.getmembers()}:
                raise ValueError('Orphaned AppleDouble source metadata: ' + name)
            destination = METADATA / artifact['sha256'][:16] / (str(len(metadata_records)) + '.appledouble')
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                if destination.read_bytes() != payload:
                    raise ValueError('Previously retained archive metadata differs')
            else:
                destination.write_bytes(payload)
            metadata_records.append({'member': name, 'bytes': len(payload), 'sections': sections,
                                     'retained_identity': audit.record(destination)})
        adjusted = {(prefix + name): Path(path) for name, path in expected.items()}
        if set(ordinary) != set(adjusted):
            raise ValueError('Archive compiled source file inventory differs: ' + str(archive))
        for name, path in adjusted.items():
            if source.extractfile(ordinary[name]).read() != path.read_bytes():
                raise ValueError('Archive source member bytes differ: ' + name)
    return {'archive': artifact, 'noncached_files': len(expected), 'all_file_bytes_equal': True,
            'cache_exclusion': '__pycache__ and .pyc only', 'appledouble_metadata': metadata_records,
            'metadata_policy': 'All extra metadata retained and hashed; AppleDouble header/table/bounds/counterpart checked; no extra compiled source ignored'}


def readiness_write(path, report):
    report['reproducer'] = audit.record(__file__)
    report['original_sealed_reproducer'] = audit.record(HERE / 'audit_public_freeze.py')
    report['private_access_authorized'] = False
    report['gate'] = 'core_readiness_only; final execution augmentation and independent public artifact audit remain required'
    if report.get('passed'):
        report['status'] = 'passed_public_only_core_freeze_readiness'
    write_json(path, report)


audit.archive_equal = archive_equal
audit.write_json = readiness_write

if __name__ == '__main__':
    audit.main()
