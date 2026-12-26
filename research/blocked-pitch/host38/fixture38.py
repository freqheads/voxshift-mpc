"""Generate the declared synthetic MPC loop using shared signal and PCM APIs."""
from pathlib import Path
import argparse
import importlib.util
import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.pcm import write_pcm24
from dsp_lab.provenance import sha256, toolchain, write_json

REPO = Path(__file__).resolve().parents[3]
FACTORY = REPO / 'research/blocked-pitch/practical35/native/practical35.py'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert sha256(FACTORY) == '02b8a97e0508f15184a73f31fb3dd536302d7005d1722a1877119e5d911f1221'
    output = args.output.absolute()
    output.mkdir(parents=True, exist_ok=False)
    spec = importlib.util.spec_from_file_location('host38_synthetic_voxshift_source', FACTORY)
    source = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    case = dict(frames=88200, hz=110.5, zero_frames=0, pre_frames=0)
    audio = source.source(case)
    path = output / 'VoxShift-Host38-110p5Hz-2s.wav'
    write_pcm24(path, audio.T, 44100)
    decoded = read_stereo(path, 44100)
    assert decoded.shape == (88200, 2) and np.isfinite(decoded).all()
    write_json(output / 'fixture.json', dict(schema='voxshift-host38-synthetic-loop-v1',
        driver_sha256=sha256(__file__), factory_sha256=sha256(FACTORY), tools=toolchain(),
        file=dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size),
        sample_rate_hz=44100, frames=88200, channels=2, duration_seconds=2,
        fundamental_hz=110.5, fundamental_cycles=221, format='stereo PCM24 WAV',
        source='Existing harmonic-envelope diagnostic;96 integer harmonics, common left/right voice, right=.7*left',
        initial_phase_radians=0, private_or_user_audio=False, generated_synthetic_only=True,
        source_float32_sha256=source.digest(audio), decoded_float32_sha256=source.digest(decoded),
        decoded_peak_l=float(np.max(np.abs(decoded[:, 0]))),
        decoded_peak_r=float(np.max(np.abs(decoded[:, 1]))),
        loop_policy='Loop the entire88200frame file, no gap, normalization, warp, fades or resampling. Manual host decoding/routing must be logged; exact plugin input is not recorded.'))


if __name__ == '__main__':
    main()
