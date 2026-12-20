"""VoxShift's adopted reference fixtures, retaining historical capture IDs.

These three recipes were used by existing VoxShift captures under focus-v1
names. Keep their samples and random-draw history stable here; DSP Lab only
supplies parameterized operations, not this project's selected fixture suite.
"""
import numpy as np
from dsp_lab.signals import time_axis, tone, stereo, level_window, normal_noise

SR = 48000


def probe(name):
    """Build one selected three-second VoxShift comparison input at 48 kHz."""
    time = time_axis(SR, 3 * SR)
    if name == 'tone_250_-12':
        return stereo(tone(time, 250, 10 ** (-12 / 20)))
    if name == 'stereo':
        # Different low/high tones exercise the reference's stereo behavior.
        levels = level_window(time, start=.5, end=1.5, inside=.7, outside=.03)
        return stereo(tone(time, 80) * levels, tone(time, 3000) * levels)
    if name == 'burst':
        # Preserve the discarded noise draw used by the original capture suite.
        noise = normal_noise(.15, len(time), seed=42, discard=((.08, len(time)),))
        return stereo(noise * (np.mod(time, .5) < .08))
    raise ValueError('Unknown VoxShift reference fixture: ' + name)
