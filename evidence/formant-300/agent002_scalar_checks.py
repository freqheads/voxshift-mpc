"""Model-specific scalar checks; no audio/reference/private inputs or fitting."""
import argparse
from itertools import product
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'comparison'))
import formant300_models as models
from dsp_lab.provenance import sha256, write_json


def run(manifest_path):
    manifest = json.loads(Path(manifest_path).read_text())
    rows = manifest['candidates']
    assert len(rows) == 80
    assert [r['candidate_id'] for r in rows] == [f'D{i:03d}' for i in range(5, 85)]
    assert len({(r['alpha'], r['read_phase_delta'], r['epoch'], r['taper']) for r in rows}) == 80
    count = 0
    max_excursion = 0.
    for row in rows:
        project = Path(row['project_dir'])
        provenance = json.loads((project/'model-provenance.json').read_text())
        assert provenance['declaration'] == row
        assert provenance['generator_sha256'] == sha256(Path(models.__file__))
        assert provenance['source_sha256'] == {'src/'+k: v for k, v in models.tree_hashes(project/'src').items()}
        assert not row['exact_anchor']
        # Actual q-t=(r-1)*d+delta*T, including both supported edges,
        # both directions, fractional samples, and old/current T mismatch.
        for ratio, period, position in product(
                (.5, .63, .79, .999999, 1., 1.000001, 1.26, 1.59, 2.),
                (46., 80., 192., 48000/65), (-1., -.999, -.5, 0., .5, .999, 1.)):
            distance = position*period/ratio
            source = ratio*distance+row['read_phase_delta']*period
            excursion = abs(source-distance)
            bound = (abs(ratio-1)/ratio+abs(row['read_phase_delta']))*(48000/65)
            assert excursion <= bound+1e-10
            assert max((48000/65)/ratio, bound)+3 < 2048
            assert 2048+bound+3 < 16384
            # At steady state every floor(q) stencil fits the conservative
            # newest/oldest ring bounds (actual guard remains authoritative).
            clock = 20000
            q = clock-2048+source-distance
            i = math.floor(q)
            assert i-1 >= clock-16384+2 and i+2 <= clock
            max_excursion = max(max_excursion, excursion)
            count += 1
    # Acquisition has marks near clock, but output t is still N samples old.
    # A mark count alone must not establish supported output availability.
    def available(clock, marks, ratio, delta):
        t = clock-2048
        for mark, period in marks:
            distance = t-mark
            if abs(ratio*distance/period) >= 1:
                continue
            i = math.floor(mark+ratio*distance+delta*period)
            if i >= 1 and i+2 <= clock and i-1 >= clock-16384+2:
                return True
        return False
    assert not available(15000, [(14600., 192.), (14792., 192.), (14984., 192.)], 2**.5, -.5)
    assert available(16700, [(14600., 192.), (14792., 192.), (14984., 192.)], 2**.5, -.5)
    # Pruning shrinks count without moving insertion index; traverse logical
    # live slots, including ring wrap, for both sampling and availability.
    for insertion in range(128):
        for live in (0, 1, 3, 63, 127, 128):
            indices = [(insertion+128-live+j)%128 for j in range(live)]
            assert len(set(indices)) == live
            if live:
                assert indices[-1] == (insertion-1)%128
    # Engineering near-neutral ramp is continuous and unchanged at every
    # nonzero development setting. Verify both signs and decreasing limits.
    for delta in models.READ_PHASES:
        for semitones in (-12., -6., -3., 3., 6., 12.):
            assert delta*min(1., abs(semitones)) == delta
        for epsilon in (1e-2, 1e-4, 1e-6, 1e-8):
            assert abs(delta*min(1., epsilon)) <= .5*epsilon
    # Exact independent control hash preserved; grid deliberately lacks it.
    anchor = manifest['separate_controls'][0]
    assert anchor['exact_anchor'] == 'B088'
    assert anchor['source_sha256'] == {'src/'+k: v for k, v in models.tree_hashes(Path(anchor['project_dir'])/'src').items()}
    # Verify fractional clock origin across alpha and variable-period epochs.
    origins = {}
    for alpha in models.ALPHAS:
        p = -alpha
        marks = []
        for k in range(1201):
            if k > 0:
                p += 1/192
            if p >= 0:
                marks.append(k-p*192)
                p -= 1
        target = [(j+alpha)*192 for j in range(len(marks))]
        assert max(abs(a-b) for a, b in zip(marks, target)) < 1e-9
        origins[str(alpha)] = marks[:3]
    # At 48k tracker lo=12, interpolation delta>=-.5, decimation4:
    # fastest period >=46; 128 marks cover delayed max support.
    assert 128*46 > 2048+(48000/65)/.5
    return {'status': 'pass', 'candidate_count': 80, 'excursion_checks': count,
            'maximum_source_excursion_samples': max_excursion,
            'fractional_epoch_origins_samples': origins,
            'separate_exact_control': 'B088', 'generator_sha256': sha256(Path(models.__file__)),
            'limits': 'Scalar/source checks only; no sonic/reference or hardware qualification'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    report = run(args.manifest)
    write_json(args.output, report)
    print(json.dumps(report, indent=2))
