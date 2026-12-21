#!/usr/bin/env python3
"""Generate the opt-in F200 phase/support/gain grid from frozen Track B models.

This module owns VoxShift model equations only. It does not build, render,
capture, fit coefficients, or change released/installed plugin sources.
"""
import argparse
from itertools import product
import json
from pathlib import Path
import shutil

from dsp_lab.provenance import sha256, write_json
import formant100_wet as wet

PHASES = (0., .25, .5, .75, 1., 1.25, 1.5)
SUPPORTS = (.75, 1., 1.25)
GAINS = (0., .5)
PLACEMENTS = ('post', 'pre')
DEFINITIONS = {'VOXSHIFT_EXPERIMENTAL_FORMANT': 2, 'F100_EPOCH': 0,
               'F100_TAPER': 2, 'F100_SUPPORT': 0, 'F100_INTERPOLATION': 1}


def grid():
    """Return 84 declarations; NEW agents 004..087 each own one candidate."""
    rows = []
    for number, (phase, support, gain, placement) in enumerate(
            product(PHASES, SUPPORTS, GAINS, PLACEMENTS), 4):
        anchor = phase == 1 and support == 1 and gain == .5
        rows.append({
            'agent_number': number, 'candidate_id': f'C{number:03d}',
            'track': 'C', 'parent': 'A022', 'phase_offset': phase,
            'support_scale': support, 'gain_exponent': gain,
            'placement': placement, 'polynomial_order': 2,
            'definitions': dict(DEFINITIONS), 'qualified_sample_rate': 48000,
            'exact_anchor': ('B088' if placement == 'pre' else 'B086') if anchor else None,
        })
    return rows


def patch_grain(source, phase, support, gain):
    """Change three fixed equations plus their conservative causality guard.

    The active half-support is S=scale*T/r; source position is
    m+r*(t-m)+phase*(r-1)*T. Source excursion from t is bounded by
    |r-1|*(S+phase*T). The mark availability bound remains S+1.3*T.
    Original cubic history-stencil rejection remains active as a second guard.
    """
    if phase not in PHASES or support not in SUPPORTS or gain not in GAINS:
        raise ValueError('Parameters must belong to the predeclared F200 grid')
    # The identity tuple retains exact B086/B088 bytes, including comments.
    if (phase, support, gain) == (1., 1., .5):
        for anchor in (
            'double distance=delayed-mark.at,u=ratio*distance/mark.period;',
            'sum+=w*historySample(ch,mark.at+ratio*distance+1.0f*(ratio-1)*mark.period);',
            'return sum*std::pow(ratio,0.5f);',
            'const float required=std::max(support+1.3f,std::fabs(ratio-1)*(1.f+support))*periodBound+2.f;',
        ):
            wet.replace_checked(source, anchor, anchor)
        return source
    f = lambda value: f'{value:.2f}f'
    source = wet.replace_checked(source,
        '// Sampling remains m+r*(t-m)+(r-1)*T (fixed phase offset 1).',
        '// F200: S=scale*T/r; source=m+r*(t-m)+phase*(r-1)*T.')
    source = wet.replace_checked(source,
        'double distance=delayed-mark.at,u=ratio*distance/mark.period;',
        f'double distance=delayed-mark.at,u=ratio*distance/({f(support)}*mark.period);')
    source = wet.replace_checked(source,
        'sum+=w*historySample(ch,mark.at+ratio*distance+1.0f*(ratio-1)*mark.period);',
        f'sum+=w*historySample(ch,mark.at+ratio*distance+{f(phase)}*(ratio-1)*mark.period);')
    source = wet.replace_checked(source,
        'return sum*std::pow(ratio,0.5f);',
        f'return sum*std::pow(ratio,{f(gain)});')
    source = wet.replace_checked(source,
        'const float support=F100_SUPPORT==0?1.f/ratio:',
        f'const float support=F100_SUPPORT==0?{f(support)}/ratio:')
    source = wet.replace_checked(source,
        '// source excursion |r-1|*(S+T), plus the interpolation stencil.',
        '// source excursion |r-1|*(S+phase*T), plus the interpolation stencil.')
    return wet.replace_checked(source,
        'const float required=std::max(support+1.3f,std::fabs(ratio-1)*(1.f+support))*periodBound+2.f;',
        f'const float required=std::max(support+1.3f,std::fabs(ratio-1)*({f(phase)}+support))*periodBound+2.f;')


def tree_hashes(project):
    return {str(p.relative_to(project)): sha256(p)
            for p in sorted(project.rglob('*')) if p.is_file()}


def generate(*, output, frozen_project=None, color_path=wet.COLOR,
             fit_path=wet.FIT, fit_source=wet.FIT_SOURCE):
    """Write a fresh grid and byte-verify both anchors against frozen hashes.

    Output must not exist. The caller owns generated artifacts and cleanup.
    Historical source hash declarations are public scalar provenance; no vendor
    implementation or newly reserved validation input is accessed here.
    """
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    parents = wet.generate(22, output=output/'track-b-parents',
        frozen_project=frozen_project, color_path=color_path,
        fit_path=fit_path, fit_source=fit_source)
    parent_by_placement = {r['placement']: r for r in parents
                           if r['candidate_id'] in ('B086', 'B088')}
    frozen = json.loads((wet.ROOT/'evidence/formant-100/finalists-frozen.json').read_text())
    anchors = {r['candidate_id']: r for r in frozen['candidates']}
    rows = grid()
    for row in rows:
        parent = parent_by_placement[row['placement']]
        project = output/row['candidate_id']
        shutil.copytree(parent['project_dir'], project)
        engine = project/'src/VoiceEngine.h'
        engine.write_text(patch_grain(engine.read_text(), row['phase_offset'],
                                     row['support_scale'], row['gain_exponent']))
        source_hashes = tree_hashes(project/'src')
        if row['exact_anchor']:
            expected = {Path(p).name: h for p, h in
                        anchors[row['exact_anchor']]['source_sha256'].items()}
            for name, digest in expected.items():
                if source_hashes.get(name) != digest:
                    raise ValueError('Frozen anchor source mismatch: '+row['exact_anchor']+'/'+name)
        row['project_dir'] = str(project)
        # Replace inherited declaration/provenance: its files describe the parent.
        (project/'wet-provenance.json').unlink()
        write_json(project/'model-provenance.json', {
            'declaration': row, 'source_sha256': {'src/'+k: v for k, v in source_hashes.items()},
            'manifest_sha256': sha256(project/'plugin.json'),
            'generator_sha256': sha256(Path(__file__)),
            'parent_generator_sha256': sha256(Path(wet.__file__)),
            'parent_model_provenance': json.loads((Path(parent['project_dir'])/'wet-provenance.json').read_text()),
            'causality_bound': 'max(scale/r+1.3, abs(r-1)*(phase+scale/r))*periodBound+2 < N',
            'selection_data': 'All prior rounds, including their validation, are development',
            'limits': '48 kHz only; no listening, sonic identity, or hardware qualification',
        })
    manifest = {'protocol': 'f200-grain-phase-support-gain-v1',
        'equations': {'source': 'm+r*(t-m)+phase*(r-1)*T',
                      'half_support': 'scale*T/r', 'gain': 'r**exponent'},
        'selection_data': 'All prior rounds, including their validation, are development',
        'candidates': rows}
    write_json(output/'candidates.json', manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--frozen-project', type=Path, default=wet.ROOT/'plugins/VoxShift')
    args = parser.parse_args()
    manifest = generate(output=args.output, frozen_project=args.frozen_project)
    print(json.dumps({'manifest': str(args.output/'candidates.json'),
                      'count': len(manifest['candidates']),
                      'anchors': {r['candidate_id']: r['exact_anchor'] for r in
                                  manifest['candidates'] if r['exact_anchor']}}, indent=2))


if __name__ == '__main__':
    main()
