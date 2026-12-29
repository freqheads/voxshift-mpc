#!/usr/bin/env python3
"""Fixed mathematical controls for Native47 RMS-window interpretation.

No plugin, audio file, private reference, tracker, renderer or timing is used.
Only exact finite-trigonometric-sum energies and retained public scalar fields
are evaluated. This is a study-specific derivation, not reusable infrastructure.
"""
import cmath
import hashlib
import json
import math
from pathlib import Path

RATE = 44100
SOURCE_HZ = 220
TARGET_HZ = 110
GRID = 4096
ROOT = Path(__file__).resolve().parents[5]
SCALARS = ROOT / "evidence/blocked-pitch/dropout42/parabolic47-native-analysis01/analysis.json"


def squared_coefficients(harmonics, phases):
    # sin(k*theta+phi_k) = c_k exp(i*k*theta) + conj(c_k) exp(-i*k*theta).
    c = {k: cmath.exp(1j * phases(k)) / (2j)
         for k in range(1, harmonics + 1)}
    c.update({-k: value.conjugate() for k, value in list(c.items())})
    return [sum(c[k] * c.get(m-k, 0) for k in c)
            for m in range(2*harmonics + 1)]


def energy_coefficients(d, hz, frames):
    omega = 2*math.pi*hz/RATE
    return [d[0].real] + [
        2*d[m]*cmath.exp(1j*m*omega*(frames-1)/2)
        * math.sin(frames*m*omega/2)/(frames*math.sin(m*omega/2))
        for m in range(1, len(d))]


def energy(q, theta):
    return q[0] + sum((q[m]*cmath.exp(1j*m*theta)).real
                      for m in range(1, len(q)))


def bounded_grid(q):
    values = [energy(q, 2*math.pi*j/GRID) for j in range(GRID)]
    # A smooth periodic extremum lies at most half a grid step from a sample.
    # Its derivative is zero; Taylor's remainder gives the conservative margin.
    first = sum(m*abs(q[m]) for m in range(1, len(q)))
    second = sum(m*m*abs(q[m]) for m in range(1, len(q)))
    margin = second*(2*math.pi/GRID)**2/8
    return {"sample_min": min(values), "sample_max": max(values),
            "lower_bound": min(values)-margin,
            "upper_bound": max(values)+margin,
            "derivative_bound": first, "second_derivative_bound": second,
            "extremum_margin": margin}


def control(name, harmonics, phases, frames):
    d = squared_coefficients(harmonics, phases)
    x = energy_coefficients(d, SOURCE_HZ, frames)
    y = energy_coefficients(d, TARGET_HZ, frames)
    bx, by = bounded_grid(x), bounded_grid(y)
    assert bx["lower_bound"] > 0 and by["lower_bound"] > 0
    step = 2*math.pi*TARGET_HZ*frames/RATE

    def relative(theta):
        return 10*math.log10(energy(y, theta)/energy(x, 2*theta))

    adjacent = [abs(relative(2*math.pi*j/GRID+step)
                    - relative(2*math.pi*j/GRID)) for j in range(GRID)]
    l2 = 10/math.log(10) * (
        by["second_derivative_bound"]/by["lower_bound"]
        + (by["derivative_bound"]/by["lower_bound"])**2
        + 4*bx["second_derivative_bound"]/bx["lower_bound"]
        + 4*(bx["derivative_bound"]/bx["lower_bound"])**2)
    delta_upper = max(adjacent) + l2*(2*math.pi/GRID)**2/4
    levels = [relative(j*step) for j in range(12348//frames)]
    return {"case": name, "harmonics": harmonics, "frames": frames,
            "window_ms": 1000*frames/RATE,
            "source_cycles": SOURCE_HZ*frames/RATE,
            "target_cycles": TARGET_HZ*frames/RATE,
            "stationary_coefficient_AM": 0,
            "source_window_energy": bx, "target_window_energy": by,
            "phase_grid": GRID,
            "adjacent_relative_db_phase_grid_max": max(adjacent),
            "adjacent_relative_db_certified_upper": delta_upper,
            "fixed_start_frame": 0,
            "fixed_start_relative_db": levels,
            "fixed_start_adjacent_relative_db_max": max(
                (abs(b-a) for a, b in zip(levels, levels[1:])), default=0)}


def direct_scalar_energy(harmonics, phases, hz, frames, theta):
    # Independent pointwise mathematical identity check; no arrays/audio retained.
    return sum(sum(math.sin(k*(2*math.pi*hz*n/RATE+theta)+phases(k))
                   for k in range(1, harmonics+1))**2
               for n in range(frames))/frames


def main():
    cases = [("single-sine", 1, lambda k: 0),
             ("equal20-sine-phase0", 20, lambda k: 0),
             ("equal20-common-partial-phase-quarter", 20, lambda k: math.pi/2),
             ("equal20-time-shift-quarter", 20, lambda k: k*math.pi/2)]
    results = [control(name, h, phase, frames)
               for name, h, phase in cases for frames in (441, 2205, 4410)]
    checks = []
    for name, h, phase in (cases[0], cases[-1]):
        for frames in (441, 2205):
            for hz in (SOURCE_HZ, TARGET_HZ):
                q = energy_coefficients(squared_coefficients(h, phase), hz, frames)
                for theta in (0, .3, 2.1):
                    a = energy(q, theta)
                    b = direct_scalar_energy(h, phase, hz, frames, theta)
                    checks.append(abs(a-b))
    assert max(checks) < 2e-12, max(checks)
    assert all(r["adjacent_relative_db_phase_grid_max"] < 2e-12
               for r in results if r["frames"] == 4410)
    scalar = json.loads(SCALARS.read_text())
    retained = {}
    for case in scalar["cases"]:
        if case["id"] not in ("equal20-Fs44100-F0220-phase025", "steady220"):
            continue
        retained[case["id"]] = {
            length: {role: {name: values[name]["all"] for name in
                            ("wet_relative_level_change_absolute_db",
                             "output_relative_level_change_absolute_db")}
                     for role, values in window["roles"].items()}
            for length, window in case["envelopes"].items()}
    result = {"schema": "voxshift-window-phase47-math-v1",
              "scope": "Stationary finite-harmonic mathematical controls only; not actual-output stationarity, AM, sound or CPU acceptance",
              "rate": RATE, "source_hz": SOURCE_HZ, "target_hz": TARGET_HZ,
              "controls": results,
              "independent_pointwise_checks": len(checks),
              "max_energy_absolute_error": max(checks),
              "integer_cycle_null_frames": 4410,
              "retained_scalar_input": {"path": str(SCALARS),
                  "sha256": hashlib.sha256(SCALARS.read_bytes()).hexdigest()},
              "retained_native_result_identity": scalar["source_result"],
              "retained_observations": retained,
              "media_trace_private_input_reference_rows_or_device_read": False,
              "native_or_renderer_execution": False}
    destination = Path(__file__).with_name("analytic-result.json")
    destination.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print(json.dumps({"result": str(destination),
                      "pointwise_checks": len(checks),
                      "maximum_energy_error": max(checks)}))


if __name__ == "__main__":
    main()
