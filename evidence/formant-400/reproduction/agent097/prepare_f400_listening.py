#!/usr/bin/env python3
"""F400 policy adapter for DSP Lab's existing byte-preserving ABX API.

No capture discovery, hosting, rendering, alignment, gain adjustment or grading.
The private source map is supplied only after root's explicit SAME097 signal.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.metadata
import json
from pathlib import Path
import secrets
import subprocess
import sys

from dsp_lab.listening import prepare_abx


BASE = Path(__file__).resolve().parent
PIN = "ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634"
CASES = tuple(f"user-{i:02d}/formant{shift:+d}" for i in range(4) for shift in (-3, 3))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text())


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def check_pin() -> None:
    package = importlib.metadata.distribution("freqheads-dsp-lab")
    direct = json.loads(package.read_text("direct_url.json"))
    require(direct["vcs_info"]["commit_id"] == PIN, "DSP Lab pin mismatch")


def outside_git(path: Path) -> None:
    result = subprocess.run(
        ["git", "-C", str(path if path.is_dir() else path.parent),
         "rev-parse", "--show-toplevel"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
    )
    require(result.returncode != 0, "Private listening material must be outside Git")


def prepare(source_map_path: Path) -> dict:
    # These checks run only in the expressly authorized mode below. There is no
    # default F400 capture location and no search for reserved artifacts.
    private = (BASE / "private").resolve(strict=True)
    outside_git(BASE)
    require(private in source_map_path.parents, "Source map must be in the private directory")
    require(source_map_path.is_file(), "Private source map missing")
    private.chmod(0o700)
    source_map_path.chmod(0o600)
    source_map_hash = digest(source_map_path)
    source_map = read_json(source_map_path)
    require(source_map.get("schema") == "voxshift-f400-listening-sources-v1", "Unexpected source map schema")
    require(source_map.get("freeze_complete") is True, "Complete freeze is required")
    require(source_map.get("validation_retained") is True, "Agent096 validation outcome must be retained")
    require(source_map.get("same097_signal_received") is True, "SAME097 declaration is required")
    freeze_hash = source_map.get("freeze_sha256", "")
    require(len(freeze_hash) == 64 and all(c in "0123456789abcdef" for c in freeze_hash), "Freeze SHA-256 is required")
    finalist_ids = source_map.get("frozen_finalist_ids")
    require(isinstance(finalist_ids, list) and 1 <= len(finalist_ids) <= 3,
            "One to three frozen finalists are required")
    require(len(set(finalist_ids)) == len(finalist_ids), "Finalists must be deduplicated")
    require(all(isinstance(item, str) and item for item in finalist_ids), "Invalid finalist identity")
    sessions = source_map.get("sessions", [])
    require(isinstance(sessions, list), "Sessions must be a list")
    expected = Counter([("finalist", item) for item in finalist_ids] +
                       [("calibration", "original"), ("calibration", "B088")])
    actual = Counter((item.get("kind"), item.get("processor_identity")) for item in sessions)
    require(actual == expected, "Require every frozen finalist plus original/B088 calibration sessions")
    require(not (BASE / "public").exists(), "Use a fresh preparation directory; existing public sessions are retained")
    require(not (private / "keys").exists(), "Use a fresh key directory; existing keys are retained")

    # Preflight every pair before any session is produced. Source maps and their
    # processor identities never enter the participant directory.
    validated = []
    original_hashes = {}
    input_hashes = {}
    reference_hashes = {}
    for session in sessions:
        pairs = session.get("pairs", [])
        require(isinstance(pairs, list) and len(pairs) == 8, "Exactly eight declared cases per session are required")
        require(Counter(pair.get("case_id") for pair in pairs) == Counter(CASES), "Session case set differs from declaration")
        prepared = []
        for case_number, case_id in enumerate(CASES, 1):
            pair = next(pair for pair in pairs if pair["case_id"] == case_id)
            input_hash = pair.get("prepared_input_sha256", "")
            require(len(input_hash) == 64 and all(c in "0123456789abcdef" for c in input_hash),
                    "Sealed prepared-input SHA-256 is required")
            require(input_hashes.setdefault(case_id, input_hash) == input_hash,
                    "The same case must use the same prepared input in every session")
            label_prefix = "Calibration baseline" if session["kind"] == "calibration" else "Finalist comparison"
            item = {"id": case_id, "label": f"{label_prefix} — case {case_number:02d}"}
            for source_role, api_role in (("reference", "first"), ("processor", "second")):
                source = pair[source_role]
                path = Path(source["path"]).resolve(strict=True)
                require(path.is_file() and path.suffix.lower() == ".wav", "Captured WAV required")
                require(digest(path) == source["sha256"], "Declared capture hash mismatch")
                if source_role == "reference":
                    require(reference_hashes.setdefault(case_id, source["sha256"]) == source["sha256"],
                            "The same case must use the same reference capture in every session")
                original_hashes[path] = source["sha256"]
                item[api_role] = str(path)
                item[api_role + "_sha256"] = source["sha256"]
            prepared.append(item)
        validated.append((session["kind"], session["processor_identity"], prepared))

    (private / "keys").mkdir(mode=0o700)
    scalar_sessions = []
    for kind, identity, pairs in validated:
        opaque = secrets.token_hex(12)
        public_dir = BASE / "public" / opaque
        key_path = private / "keys" / (opaque + ".json")
        result = prepare_abx(
            pairs, public_dir, answer_key=key_path,
            seed=secrets.randbits(128), trials_per_pair=4,
            metadata={"study": "F400", "kind": kind, "processor_identity": identity,
                      "freeze_sha256": freeze_hash, "private_source_map_sha256": source_map_hash,
                      "startup_timing_cues": "Unchanged startup, latency, levels and tails remain audible",
                      "listener_verdict": None},
        )
        public = read_json(public_dir / "session.json")
        key = read_json(key_path)
        require(result["trial_count"] == len(public["trials"]) == len(key["trials"]) == 32,
                "Unexpected trial count")
        require(public["session_id"] == key["session_id"], "Session/key mismatch")
        require(set(public) == {"schema", "session_id", "trials"}, "Unexpected public fields")
        require(public_dir not in key_path.parents, "Key must be outside its public session")
        private_pairs = {pair["id"]: pair for pair in key["pairs"]}
        public_trials = {trial["id"]: trial for trial in public["trials"]}
        balance = Counter()
        file_count = 0
        for trial in key["trials"]:
            shown = public_trials[trial["trial_id"]]
            require(set(shown) == {"id", "label", "audio"}, "Unexpected public trial fields")
            require(set(shown["audio"]) == {"A", "B", "X"}, "Unexpected playback roles")
            require(len(set(shown["audio"].values())) == 3, "X must use a distinct opaque filename")
            balance[(trial["pair_id"], trial["A"], trial["X"] == trial["A"])] += 1
            for button, relative in shown["audio"].items():
                destination = (public_dir / relative).resolve(strict=True)
                require(public_dir in destination.parents, "Public audio must remain inside session")
                source = private_pairs[trial["pair_id"]][trial[button]]
                require(digest(destination) == source["sha256"], "Public WAV bytes differ from capture")
                file_count += 1
        expected_balance = Counter((case, role, x_is_a) for case in CASES
                                   for role in ("first", "second") for x_is_a in (False, True))
        require(balance == expected_balance, "A/B × X counterbalance differs from declaration")
        require(file_count == 96, "Unexpected public audio copy count")
        require(not any(path.suffix.lower() in {".json", ".html"} and
                        any(token in path.read_text() for token in
                            (str(private), str(source_map_path), '"seed"', '"correct_answer"', '"processor_identity"'))
                        for path in public_dir.rglob("*") if path.is_file()),
                "Private metadata leaked to public text")
        scalar_sessions.append({"session_id": public["session_id"], "kind": kind,
                                "pair_count": 8, "trial_count": 32, "audio_copies_verified": 96,
                                "byte_identity_verified": True, "counterbalance_verified": True,
                                "key_separation_verified": True})
    require(all(digest(path) == expected_hash for path, expected_hash in original_hashes.items()),
            "Original capture changed during preparation")
    require(digest(source_map_path) == source_map_hash, "Private source map changed during preparation")
    summary = {"schema": "voxshift-f400-listening-summary-v1", "status": "prepared",
               "dsp_lab_pin": PIN, "same_case_count": 8, "trials_per_session": 32,
               "sessions": scalar_sessions, "raw_wavs_unchanged": True,
               "startup_timing_cues_disclosed": True, "listener_responses": 0,
               "listener_verdict": None}
    (BASE / "preparation-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check-plan", action="store_true", help="Check public declaration and installed pin only")
    modes.add_argument("--same097", action="store_true", help="Use only after root explicitly sends SAME097")
    parser.add_argument("--private-source-map", type=Path, help="Private source map, supplied after SAME097")
    args = parser.parse_args()
    check_pin()
    if args.check_plan:
        require(args.private_source_map is None, "Plan check does not accept or inspect a source map")
        print(json.dumps({"status": "prepared_waiting_for_SAME097", "dsp_lab_pin": PIN,
                          "same_cases": CASES, "trials_per_session": 32,
                          "baseline_sessions": ["original calibration", "B088 calibration"],
                          "capture_access": False, "listener_verdict": None}, indent=2))
        return
    require(args.private_source_map is not None, "Private source map is required after SAME097")
    print(json.dumps(prepare(args.private_source_map.resolve()), indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"F400 listening preparation stopped: {error}", file=sys.stderr)
        raise
