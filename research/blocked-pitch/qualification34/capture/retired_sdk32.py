"""VoxShift SDK32 retired dependency-artifact contracts; standard library only."""
from pathlib import Path

EXPECTED={
    'native':{'path':'/private/tmp/voxshift-snapshot32-sdk-preparation/dependencies/candidate32-native.d',
              'bytes':86197,'sha256':'923ba0bae63183141d5da3c9cde294d35e750b90c12f6e1ccb1013138ae4497c','dependency_count':891},
    'arm64':{'path':'/private/tmp/voxshift-snapshot32-sdk-preparation/dependencies/candidate32-arm64.d',
             'bytes':134686,'sha256':'4ec59bddfb2030ce1ec08dc9eba7dfa1493e48ab26458d018454c86caec9d65b','dependency_count':1000},
}


def sdk32_retired_dependency_contract(manifest,verification,cleanup):
    if set(manifest.get('sdk_depfiles',{}))!={row['path'] for row in EXPECTED.values()}:
        raise ValueError('Exactly the two original SDK32 depfile identities are required')
    if (cleanup.get('schema')!='voxshift-completed32-bounded-scratch-cleanup-v1'
            or cleanup.get('status')!='completed' or cleanup.get('all_removed_paths_verified_absent') is not True
            or cleanup.get('removed_file_count')!=cleanup.get('planned_file_count')
            or cleanup.get('removed_bytes')!=cleanup.get('planned_bytes')
            or len(cleanup.get('files',[]))!=cleanup.get('planned_file_count')):
        raise ValueError('Completed exact SDK32 cleanup receipt required')
    if set(verification.get('compiled_dependencies',{}))!=set(EXPECTED):
        raise ValueError('Both original per-target SDK32 dependency maps are required')
    selected={}
    for target,expected in EXPECTED.items():
        path=expected['path'];recorded=manifest['sdk_depfiles'][path]
        checked=verification['compiled_dependencies'].get(target,{})
        removed=[row for row in cleanup.get('files',[]) if row.get('path')==path]
        if (len(removed)!=1 or removed[0]!={k:expected[k] for k in ('path','bytes','sha256')}
                or recorded!={k:expected[k] for k in ('path','sha256')}
                or any(checked.get(k)!=expected[k] for k in ('path','sha256','dependency_count'))
                or len(checked.get('all_actual_dependency_sha256',{}))!=expected['dependency_count']):
            raise ValueError('Original SDK32 depfile path/hash/size/dependency inventory differs: '+target)
        selected[target]=dict(expected,artifact_status='retired_per_completed_cleanup32_not_recovered')
    return selected


def sdk32_physical_hash_contract(recorded,observed):
    if not recorded or observed!=recorded:
        raise ValueError('Physically rehashed original SDK32 source/header/dependency/library identity differs')


def sdk32_physical_file_map(recorded,hash_file):
    observed={path:hash_file(Path(path)) for path in recorded}
    sdk32_physical_hash_contract(recorded,observed)
    return observed
