"""Prospective synthetic fixtures for rolling adaptive CPU approximations.

These diagnostic recipes are VoxShift policy. Signal generation, hashes,
transport, metrics and scratch ownership are supplied by DSP Lab. No recording,
musical phrase, expected pitch trajectory or fitted alignment enters the DSP.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib

import numpy as np

from dsp_lab.signals import normal_noise, stereo, time_axis, tone


@dataclass(frozen=True)
class Case:
    name: str
    rate: int
    kind: str
    hz: float = 110.0
    pitch: float = 7.0
    formant: float = -3.0
    link: int = 0
    mode: int = 0
    drive: float = 0.0
    mix: float = 1.0
    bypass: int = 0
    gain: float = 1.0
    seconds: float = 0.24
    scenario: str = "steady"

    @property
    def controls(self):
        return [self.pitch, self.formant, self.link, self.mode, self.drive,
                self.mix, self.bypass, self.gain]


def cases():
    """Fixed source-only list; never select or exclude by candidate output."""
    result = []
    for rate in (8000, 44100, 48000, 96000, 192000):
        specs = [
            ("harmonic65", dict(hz=65, pitch=12, formant=-12)),
            ("harmonic110", {}),
            ("harmonic220", dict(hz=220, pitch=-12, formant=12)),
            ("harmonic800", dict(hz=800, pitch=12, formant=12)),
            ("sine1000", dict(hz=1000, pitch=-12, formant=-12)),
            ("antiphase220", dict(hz=220, pitch=12, formant=0)),
            ("phase220", dict(hz=220, pitch=-12, formant=0)),
            ("left110", dict(pitch=12, formant=-12)),
            ("right110robot", dict(mode=2)),
            ("quantize123", dict(hz=123, pitch=-5, formant=5, mode=1)),
            ("events110", dict(seconds=.8, scenario="events")),
            ("silence", {}),
            ("noise", {}),
            ("hf-burst", dict(seconds=.4)),
            ("level-jump", dict(seconds=.4)),
            ("glide", dict(seconds=.4)),
        ]
        for kind, options in specs:
            result.append(Case(f"{rate}-{kind}", rate, kind, **options))
    for pitch in (-12, 0, 12):
        for formant in (-12, 0, 12):
            result.append(Case(f"48000-grid-p{pitch}-f{formant}", 48000,
                               "harmonic110", pitch=pitch, formant=formant))
    for name, options in [
        ("drive", dict(drive=1)), ("mix", dict(mix=.37)),
        ("dry", dict(mix=0)), ("bypass", dict(bypass=1)),
        ("linked", dict(pitch=-5, formant=-5, link=1)),
        ("gain", dict(gain=.5)),
    ]:
        result.append(Case(f"48000-{name}", 48000, "harmonic110", **options))
    return result


def source(case):
    """Return full-band stereo float32; deterministic RNG and Nyquist guard."""
    t = time_axis(case.rate, round(case.seconds * case.rate))
    x = np.zeros_like(t)
    if case.kind == "silence":
        return stereo(x, x).astype(np.float32)
    if case.kind == "noise":
        x = normal_noise(.03, t.shape, seed=707)
    elif case.kind == "glide":
        # A diagnostic logarithmic sweep, identical phase in both channels.
        f0, f1 = 65., min(700., case.rate / 8.)
        k = np.log(f1 / f0) / case.seconds
        phase = 2 * np.pi * f0 * np.expm1(k * t) / k
        x = .15 * np.sin(phase)
    elif case.kind == "sine1000":
        x = tone(t, case.hz, .15)
    else:
        for harmonic in range(1, 9):
            if harmonic * case.hz >= case.rate * .475:
                break
            x += tone(t, harmonic * case.hz, .15 / harmonic)
    if case.kind == "events110":
        x = np.where(t < case.seconds / 2, x, tone(t, 220., .15))
        x = np.where(t < case.seconds * .8125, x, 0.)
    if case.kind == "hf-burst":
        high = min(12000., case.rate * .375)
        x += np.where((t >= .2) & (t < .3), tone(t, high, .12), 0.)
    if case.kind == "level-jump":
        x *= np.where(t < .2, .1, 1.)
    right = .7 * x
    if case.kind == "phase220":
        right = .7 * tone(t + .7 / (2 * np.pi * case.hz), case.hz, .15)
        # The left/right fixture here is a single sine with the declared phase.
        x = tone(t, case.hz, .15)
    elif case.kind == "antiphase220":
        right = -x
    elif case.kind == "left110":
        right = np.zeros_like(x)
    elif case.kind == "right110robot":
        right, x = x, np.zeros_like(x)
    return stereo(x, right).astype(np.float32)


def manifest():
    """Freeze source bytes and accepted core controls before approximations."""
    rows = []
    for case in cases():
        audio = source(case)
        rows.append(dict(case.__dict__, frames=len(audio), controls=case.controls,
                         input_sha256=hashlib.sha256(audio.tobytes()).hexdigest()))
    return rows
