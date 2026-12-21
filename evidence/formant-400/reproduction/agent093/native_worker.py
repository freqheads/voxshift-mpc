"""Thin VoxShift-specific fresh-process worker; transport stays in DSP Lab."""
from pathlib import Path
import contextlib
import json
import platform
import resource
import sys
import time
import traceback

import numpy as np
from dsp_lab.provenance import sha256, write_json


def main():
    config_path, manifest_path, diagnostics_path = map(Path, sys.argv[1:4])
    with diagnostics_path.open("x") as diagnostics, contextlib.redirect_stderr(diagnostics):
        try:
            config = json.loads(config_path.read_text())
            sys.path.insert(0, str(Path(config["adapter"]).parent))
            from candidate_host import render
            if sha256(config["adapter"]) != config["adapter_sha256"]:
                raise ValueError("adapter identity changed")
            if sha256(config["plugin"]) != config["plugin_sha256"]:
                raise ValueError("binary identity changed")
            raw = sys.stdin.buffer.read()
            if not raw or len(raw) % 8:
                raise ValueError("Expected nonempty complete interleaved stereo float32")
            source = np.frombuffer(raw, dtype="<f4").reshape(-1, 2)
            before = resource.getrusage(resource.RUSAGE_SELF)
            started = time.perf_counter()
            output, metadata = render(config["plugin"], source, config["rate"],
                                      config["block"], config["controls"])
            elapsed = time.perf_counter() - started
            after = resource.getrusage(resource.RUSAGE_SELF)
            if platform.system() != "Darwin":
                raise ValueError("Declared ru_maxrss byte semantics require macOS")
            metadata["agent093_resources"] = {
                "worker_render_elapsed_seconds": elapsed,
                "worker_render_user_cpu_seconds": after.ru_utime - before.ru_utime,
                "worker_render_system_cpu_seconds": after.ru_stime - before.ru_stime,
                "whole_process_peak_rss_bytes": int(after.ru_maxrss),
                "whole_process_peak_rss_before_render_bytes": int(before.ru_maxrss),
                "scope": "Whole fresh Python process and adapter render; not isolated native callback CPU or plugin-only memory",
            }
            write_json(manifest_path, metadata)
            sys.stdout.buffer.write(output.astype("<f4").tobytes())
        except BaseException as error:
            traceback.print_exc()
            write_json(manifest_path.with_name("failure.json"), {
                "status": "failed", "error_type": type(error).__name__,
                "error": str(error), "config": str(config_path),
                "retry": False,
            })
            raise


if __name__ == "__main__":
    main()
