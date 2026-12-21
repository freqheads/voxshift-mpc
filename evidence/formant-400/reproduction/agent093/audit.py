"""F400 native rate/block/resource policy, composing existing DSP Lab mechanisms."""
from pathlib import Path
import argparse
import hashlib
import importlib
import json
import platform
import sys
import time
import traceback

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import linear_fade, normal_noise, stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

HERE = Path(__file__).resolve().parent
PROTOCOL_PATH = HERE / "predeclared-protocol.json"
WORKER = HERE / "native_worker.py"
PROTOCOL = json.loads(PROTOCOL_PATH.read_text())
ADAPTER = Path(PROTOCOL["host_policy"]["adapter"])


def audio_hash(audio):
    return hashlib.sha256(np.asarray(audio, dtype="<f4").tobytes()).hexdigest()


def sources(rate):
    specification = PROTOCOL["synthetic_signal"]
    lead = round(specification["leading_silence_seconds"] * rate)
    active = round(specification["active_seconds"] * rate)
    tail = round(specification["trailing_silence_seconds"] * rate)
    timestamps = time_axis(rate, active)
    channels = []
    for frequency in (specification["left_fundamental_hz"],
                      specification["right_fundamental_hz"]):
        channels.append(sum(tone(timestamps, frequency * harmonic, amplitude)
                            for harmonic, amplitude in zip(
                                specification["harmonic_indices"],
                                specification["harmonic_amplitudes"])))
    excitation = np.column_stack(channels)
    excitation += normal_noise(specification["noise_standard_deviation"],
                               excitation.shape, seed=specification["noise_seed"])
    excitation *= linear_fade(timestamps, active / rate,
                              specification["linear_fade_seconds"])[:, None]
    excitation[round(0.1875 * rate)] += [0.08, -0.06]
    padded = np.zeros((lead + active + tail, 2), dtype=np.float64)
    padded[lead:lead + active] = excitation
    diagnostic = stereo(padded[:, 0], padded[:, 1])
    impulse = np.zeros_like(diagnostic)
    impulse[lead] = PROTOCOL["neutral_impulse"]["amplitudes"]
    return diagnostic, impulse, lead


def runtime_hashes():
    paths = [Path(sys.executable).resolve(), ADAPTER, HERE / "audit.py", WORKER,
             PROTOCOL_PATH]
    for name in ("dsp_lab.hosts", "dsp_lab.signals", "dsp_lab.metrics",
                 "dsp_lab.provenance", "dsp_lab.workspace"):
        paths.append(Path(importlib.import_module(name).__file__).resolve())
    return {str(path): sha256(path) for path in paths}


def preflight_plan():
    inputs = {}
    for rate in PROTOCOL["sample_rates_hz"]:
        diagnostic, impulse, lead = sources(rate)
        inputs[str(rate)] = {
            "frames": len(diagnostic), "duration_seconds": len(diagnostic) / rate,
            "diagnostic_sha256": audio_hash(diagnostic),
            "impulse_sha256": audio_hash(impulse), "impulse_frame": lead,
            "diagnostic_peak": float(np.max(np.abs(diagnostic))),
        }
    return {
        "status": "prepared; no native execution", "protocol": PROTOCOL,
        "runtime_hashes": runtime_hashes(), "dsp_lab": toolchain(),
        "python": sys.version, "platform": platform.platform(), "inputs": inputs,
        "manifest_schema": {"binaries": [{"id": "root supplies exact identity",
            "role": "original|B088|finalist", "path": "absolute own native binary",
            "sha256": "expected exact SHA-256"}]},
        "execution": "Run this same audit.py with --manifest ROOT_SUPPLIED_JSON --output NEW_DIRECTORY; --preflight accepts comparator-only manifests",
    }


def measure_case(binary, source, rate, block, formant, repeat, kind, output, adapter_sha):
    case_id = f'{binary["id"]}-{kind}-r{rate}-b{block}-f{formant:+d}-repeat{repeat}'
    case_dir = output / "cases" / case_id
    case_dir.mkdir(parents=True, exist_ok=False)
    config = {"plugin": binary["path"], "plugin_sha256": binary["sha256"],
              "adapter": str(ADAPTER), "adapter_sha256": adapter_sha,
              "rate": rate, "block": block,
              "controls": {**PROTOCOL["controls"], "Formant": formant}}
    config_path = case_dir / "config.json"
    write_json(config_path, config)
    row = {"case_id": case_id, "binary": binary["id"], "kind": kind,
           "sample_rate_hz": rate, "block_frames": block,
           "formant_semitones": formant, "repeat": repeat,
           "frames": len(source), "input_sha256": audio_hash(source)}
    started = time.perf_counter()
    try:
        with audio_workspace():
            audio = render_float32([sys.executable, WORKER, config_path,
                                    case_dir / "manifest.json", case_dir / "stderr.txt"], source)
        elapsed = time.perf_counter() - started
        metadata = json.loads((case_dir / "manifest.json").read_text())
        duration = len(source) / rate
        row.update(status="complete", finite=bool(np.isfinite(audio).all()),
                   output_sha256=audio_hash(audio),
                   peak=float(np.max(np.abs(audio))), rms=float(rms(audio)),
                   reported_latency_samples=metadata["reported_latency_samples"],
                   parent_elapsed_seconds=elapsed,
                   parent_elapsed_over_audio_duration=elapsed / duration,
                   parent_frames_per_second=len(source) / elapsed,
                   resources=metadata["agent093_resources"],
                   settings=metadata["settings"], readback=metadata["readback"])
        if kind == "impulse":
            lead = round(PROTOCOL["synthetic_signal"]["leading_silence_seconds"] * rate)
            peaks = [int(np.argmax(np.abs(audio[:, channel]))) for channel in (0, 1)]
            row.update(input_impulse_frame=lead, raw_peak_frames=peaks,
                       measured_peak_offset_samples=[peak - lead for peak in peaks],
                       peak_values=[float(audio[peak, channel]) for channel, peak in enumerate(peaks)])
        return row, audio
    except Exception as error:
        row.update(status="failed", error_type=type(error).__name__, error=str(error),
                   elapsed_seconds=time.perf_counter() - started,
                   traceback=traceback.format_exc(), retry=False)
        write_json(case_dir / "parent-failure.json", row)
        return row, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--preflight", action="store_true")
    arguments = parser.parse_args()
    arguments.output = arguments.output.resolve()
    arguments.output.mkdir(parents=True, exist_ok=False)
    if arguments.plan:
        if arguments.manifest or arguments.preflight:
            parser.error("--plan must not include a manifest or execution mode")
        write_json(arguments.output / "plan.json", preflight_plan())
        print("Prepared plan only; no native binary loaded.")
        return
    if arguments.manifest is None:
        parser.error("Execution requires a root-supplied exact binary manifest")
    manifest_path = arguments.manifest.resolve()
    manifest = json.loads(manifest_path.read_text())
    binaries = manifest["binaries"]
    roles = [entry["role"] for entry in binaries]
    assert roles.count("original") == 1 and roles.count("B088") == 1
    assert all(role in ("original", "B088", "finalist") for role in roles)
    assert roles.count("finalist") <= 3
    assert arguments.preflight or roles.count("finalist") >= 1
    assert not arguments.preflight or roles.count("finalist") == 0
    assert len({entry["id"] for entry in binaries}) == len(binaries)
    assert all(entry["id"].replace("-", "").replace("_", "").isalnum() for entry in binaries)
    assert len({str(Path(entry["path"]).resolve()) for entry in binaries}) == len(binaries)
    for entry in binaries:
        entry["path"] = str(Path(entry["path"]).resolve(strict=True))
        assert sha256(entry["path"]) == entry["sha256"], entry["id"]
    tracked = runtime_hashes()
    tracked[str(manifest_path)] = sha256(manifest_path)
    tracked.update({entry["path"]: entry["sha256"] for entry in binaries})
    report = {"status": "running", "objective": PROTOCOL["objective"],
              "protocol": PROTOCOL, "manifest": str(manifest_path),
              "preflight_only": arguments.preflight,
              "binaries": binaries, "hashes_before": tracked,
              "dsp_lab": toolchain(), "python": sys.version,
              "platform": platform.platform(), "rows": [], "repeat_checks": [],
              "block_checks": [], "latency_checks": [],
              "expected_renders": len(binaries) * PROTOCOL["expected_renders_per_binary"]}
    report_path = arguments.output / "report.json"
    write_json(report_path, report)
    for binary in binaries:
        for rate in PROTOCOL["sample_rates_hz"]:
            diagnostic, impulse, _ = sources(rate)
            rate_rows = []
            for formant in PROTOCOL["formants_semitones"]:
                first_outputs = {}
                for block in PROTOCOL["process_blocks_frames"]:
                    repeats = []
                    for repeat in range(1, PROTOCOL["fresh_process_repeats"] + 1):
                        row, audio = measure_case(binary, diagnostic, rate, block, formant,
                                                  repeat, "diagnostic", arguments.output,
                                                  tracked[str(ADAPTER)])
                        report["rows"].append(row)
                        rate_rows.append(row)
                        repeats.append(audio)
                        write_json(report_path, report)
                    report["repeat_checks"].append({
                        "binary": binary["id"], "kind": "diagnostic", "rate": rate,
                        "block": block, "formant": formant,
                        "bytes_equal": all(audio is not None for audio in repeats)
                            and audio_hash(repeats[0]) == audio_hash(repeats[1])})
                    first_outputs[block] = repeats[0]
                baseline = first_outputs[PROTOCOL["block_reference_frames"]]
                for block, audio in first_outputs.items():
                    if block == PROTOCOL["block_reference_frames"]:
                        continue
                    valid = baseline is not None and audio is not None
                    report["block_checks"].append({
                        "binary": binary["id"], "rate": rate, "formant": formant,
                        "reference_block": PROTOCOL["block_reference_frames"], "block": block,
                        "bytes_equal": valid and audio_hash(audio) == audio_hash(baseline),
                        "max_abs_difference": float(np.max(np.abs(audio.astype(np.float64)
                            - baseline.astype(np.float64)))) if valid else None})
            impulse_outputs = []
            for repeat in range(1, PROTOCOL["neutral_impulse"]["repeats"] + 1):
                row, audio = measure_case(binary, impulse, rate, 128, 0, repeat,
                                          "impulse", arguments.output, tracked[str(ADAPTER)])
                report["rows"].append(row)
                rate_rows.append(row)
                impulse_outputs.append(audio)
                write_json(report_path, report)
            report["repeat_checks"].append({
                "binary": binary["id"], "kind": "impulse", "rate": rate,
                "block": 128, "formant": 0,
                "bytes_equal": all(audio is not None for audio in impulse_outputs)
                    and audio_hash(impulse_outputs[0]) == audio_hash(impulse_outputs[1])})
            latencies = sorted({row["reported_latency_samples"] for row in rate_rows
                                if row["status"] == "complete"})
            report["latency_checks"].append({"binary": binary["id"], "rate": rate,
                "reported_values_samples": latencies,
                "consistent": len(latencies) == 1
                    and all(row["status"] == "complete" for row in rate_rows)})
            write_json(report_path, report)
            print(binary["id"], rate, "complete; failures preserved", flush=True)
    report["hashes_after"] = {path: sha256(path) for path in tracked}
    report["identity_unchanged"] = report["hashes_after"] == report["hashes_before"]
    report["failures"] = [row["case_id"] for row in report["rows"] if row["status"] != "complete"]
    report["completed_renders"] = len(report["rows"]) - len(report["failures"])
    report["functional_gate_pass"] = (
        len(report["rows"]) == report["expected_renders"] and not report["failures"]
        and report["identity_unchanged"]
        and all(row["finite"] for row in report["rows"])
        and all(check["bytes_equal"] for check in report["repeat_checks"])
        and all(check["bytes_equal"] for check in report["block_checks"])
        and all(check["consistent"] for check in report["latency_checks"]))
    report["resource_verdict"] = "observations only; no supplied pass budget"
    report["status"] = "complete"
    write_json(report_path, report)
    print(json.dumps({key: report[key] for key in (
        "completed_renders", "expected_renders", "functional_gate_pass", "resource_verdict")}))


if __name__ == "__main__":
    main()
