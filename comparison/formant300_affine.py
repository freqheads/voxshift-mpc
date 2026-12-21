#!/usr/bin/env python3
"""Auxiliary adaptive-development affine-read family; original D80 stays frozen.

Normal-I/O phase evidence motivated this separate exploratory amendment before
private validation. These equations do not identify a unique vendor algorithm.
No transport, metrics, reference capture, fitting or validation access lives here.
"""
import argparse
from itertools import product
import json
from pathlib import Path
import shutil

from dsp_lab.provenance import sha256, write_json
import formant300_models as base

BASE_MANIFEST = Path('/private/tmp/voxshift-f300-model-review-002-v5/candidates.json')
BASE_GENERATOR_SHA256 = 'ade0bbc1e836abd314a963acccefb90b6e989dbe57f0e29c0f3fcc382317c348'
ALPHAS = (0., .5)
ADVANCES = (0., 17.5)
PROTOCOL = 'f300-affine-read-adaptive-development-v1'
AMENDMENT = (
    'Explicit adaptive DEVELOPMENT amendment after early D outcomes and independent '
    'normal-I/O frequency/phase diagnostics; not originally prespecified. All original '
    '80 D declarations, sources and outcomes remain retained unchanged. Add these '
    '16 E outcomes without changing primary endpoints or final validation policy. '
    'No private F300 validation access or tuning is permitted.')
EQUATIONS = {**base.EQUATIONS,
    'source': 'q=m+r*(t-m)+(r-1)*T_m+A*g(F); t=clock-N; A in samples',
    'safety': 'Tmax=sr/65; E=(abs(r-1)/r+abs(r-1))*Tmax+abs(A); require max(Tmax/r,E)+3<N and N+E+3<History; exact cubic source stencil and supported-mark availability retained',
}
IDENTIFIABILITY = (
    'The inherited period-scaled (r-1)*T_m term plus a fixed-sample advance is an '
    'exploratory architecture prompted by multi-frequency phase evidence. A fixed '
    'sample advance and downstream filter phase are confounded; these values do '
    'not identify source code or a unique reference mechanism. A=17.5 is fixed '
    'globally, not fitted per input/case. Existing near-zero g(F) remains engineering '
    'regularization, not an identified reference law. Epoch/tracker state and '
    'window assumptions remain conditional; no sonic-equivalence claim follows.')


def grid():
    parents = base.grid()
    rows = []
    for number, (alpha, epoch, taper, advance) in enumerate(
            product(ALPHAS, base.EPOCHS, base.TAPERS, ADVANCES)):
        parent = next(r for r in parents if r['alpha'] == alpha and
                      r['read_phase_delta'] == 0 and r['epoch'] == epoch and r['taper'] == taper)
        rows.append({k: v for k, v in parent.items()
                     if k not in ('agent_number', 'read_phase_delta', 'candidate_id', 'track', 'parent')} |
                    {'candidate_id': f'E{number:03d}', 'track': 'E',
                     'parent': parent['candidate_id'], 'advance_samples': advance,
                     'read_law': 'inherited-period-plus-fixed-sample-advance'})
    return rows


def patch_affine(source, advance):
    """Patch both the availability coordinate and audio read identically."""
    if advance not in ADVANCES:
        raise ValueError('Advance must belong to the declared auxiliary family')
    old = 'mark.at+ratio*distance+(0)*std::min(1.f,std::fabs(formant_))*mark.period'
    new = f'mark.at+ratio*distance+(ratio-1)*mark.period+({advance:.17g})*std::min(1.f,std::fabs(formant_))'
    if source.count(old) != 2:
        raise ValueError('Expected exactly the availability and sampling read coordinates')
    source = source.replace(old, new)
    source = base.wet.replace_checked(source,
        'const float sourceExcursion=(std::fabs(ratio-1)/ratio+0.0f)*maximumPeriod;',
        f'const float sourceExcursion=(std::fabs(ratio-1)/ratio+std::fabs(ratio-1))*maximumPeriod+{advance:.1f}f;')
    return base.wet.replace_checked(source,
        '// F300 independent read phase: q=m+r*(t-m)+delta*g(F)*T_m.',
        '// F300 auxiliary adaptive family: q=m+r*(t-m)+(r-1)*T_m+A*g(F).')


def generate(*, output, base_manifest=BASE_MANIFEST):
    """Copy verified frozen D delta-zero parents into a fresh E-only directory."""
    if sha256(Path(base.__file__)) != BASE_GENERATOR_SHA256:
        raise ValueError('Frozen D generator differs from the approved base identity')
    base_manifest = Path(base_manifest).resolve(strict=True)
    original = json.loads(base_manifest.read_text())
    declared = [{k: v for k, v in row.items() if k != 'project_dir'} for row in original['candidates']]
    if declared != base.grid():
        raise ValueError('Base manifest does not preserve the complete frozen D grid')
    before = sha256(base_manifest)
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    parents = {r['candidate_id']: r for r in original['candidates']}
    rows = grid()
    for row in rows:
        parent = parents[row['parent']]
        project_parent = Path(parent['project_dir'])
        parent_provenance = json.loads((project_parent/'model-provenance.json').read_text())
        hashes = {'src/'+k: v for k, v in base.tree_hashes(project_parent/'src').items()}
        if (parent_provenance['declaration'] != parent or
                parent_provenance['generator_sha256'] != BASE_GENERATOR_SHA256 or
                parent_provenance['source_sha256'] != hashes or
                parent_provenance['manifest_sha256'] != sha256(project_parent/'plugin.json')):
            raise ValueError('Frozen D parent provenance/source mismatch')
        project = output/row['candidate_id']
        project.mkdir()
        shutil.copytree(project_parent/'src', project/'src')
        shutil.copy2(project_parent/'plugin.json', project/'plugin.json')
        engine = project/'src/VoiceEngine.h'
        engine.write_text(patch_affine(engine.read_text(), row['advance_samples']))
        row['project_dir'] = str(project)
        write_json(project/'model-provenance.json', {
            'declaration': row, 'equations': EQUATIONS,
            'adaptive_development_amendment': AMENDMENT,
            'identifiability': IDENTIFIABILITY,
            'generator_sha256': sha256(Path(__file__)),
            'base_generator_sha256': BASE_GENERATOR_SHA256,
            'base_manifest': str(base_manifest), 'base_manifest_sha256': before,
            'base_model_provenance': parent_provenance,
            'source_sha256': {'src/'+k: v for k, v in base.tree_hashes(project/'src').items()},
            'manifest_sha256': sha256(project/'plugin.json'),
            'causality_bound': EQUATIONS['safety'],
            'reset': parent_provenance['reset'],
            'limits': '48 kHz development only; no private F300 data, vendor implementation, sonic identity or hardware qualification',
        })
        if hashes != {'src/'+k: v for k, v in base.tree_hashes(project_parent/'src').items()}:
            raise ValueError('Frozen D source changed during copy')
    if sha256(base_manifest) != before:
        raise ValueError('Frozen D manifest changed during generation')
    manifest = {'protocol': PROTOCOL, 'adaptive_development_amendment': AMENDMENT,
                'equations': EQUATIONS, 'identifiability': IDENTIFIABILITY,
                'base_manifest': str(base_manifest), 'base_manifest_sha256': before,
                'base_generator_sha256': BASE_GENERATOR_SHA256,
                'generator_sha256': sha256(Path(__file__)),
                'separate_controls': original['separate_controls'], 'candidates': rows}
    write_json(output/'candidates.json', manifest)
    return manifest


def scalar_check(manifest):
    """Check all E equations at support edges and near-zero ramp values."""
    import math
    assert manifest['protocol'] == PROTOCOL
    assert [{k: v for k, v in r.items() if k != 'project_dir'} for r in manifest['candidates']] == grid()
    count = 0
    maximum = 0.
    for row in manifest['candidates']:
        project = Path(row['project_dir'])
        provenance = json.loads((project/'model-provenance.json').read_text())
        assert provenance['generator_sha256'] == sha256(Path(__file__))
        assert provenance['base_generator_sha256'] == sha256(Path(base.__file__))
        assert provenance['source_sha256'] == {'src/'+k: v for k, v in base.tree_hashes(project/'src').items()}
        for r, period, u, g in product(
                (.5, .63, .79, .999999, 1., 1.000001, 1.26, 1.59, 2.),
                (46., 80., 192., 48000/65), (-1., -.999, -.5, 0., .5, .999, 1.),
                (0., .000001, .1, 1.)):
            d = u*period/r
            q = r*d+(r-1)*period+row['advance_samples']*g
            excursion = abs(q-d)
            bound = (abs(r-1)/r+abs(r-1))*(48000/65)+abs(row['advance_samples'])
            assert excursion <= bound+1e-9
            assert max((48000/65)/r, bound)+3 < 2048
            assert 2048+bound+3 < 16384
            i = math.floor(20000-2048+q-d)
            assert i+2 <= 20000 and i-1 >= 20000-16384+2
            maximum = max(maximum, excursion)
            count += 1
    return {'status': 'pass', 'candidate_count': 16, 'excursion_checks': count,
            'maximum_source_excursion_samples': maximum,
            'generator_sha256': sha256(Path(__file__)),
            'base_generator_sha256': sha256(Path(base.__file__)),
            'limits': 'Scalar/source checks only; no audio-fidelity claim'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--base-manifest', type=Path, default=BASE_MANIFEST)
    args = parser.parse_args()
    manifest = generate(output=args.output, base_manifest=args.base_manifest)
    report = scalar_check(manifest)
    write_json(args.output/'scalar-checks.json', report)
    print(json.dumps({'manifest': str(args.output/'candidates.json'), **report}, indent=2))


if __name__ == '__main__':
    main()
