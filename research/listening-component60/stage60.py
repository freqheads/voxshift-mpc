"""Copy four audited component WAVs into one new local DSP Lab A/B session.

No rendering, source decoding, plugin loading, key reading or key hashing.
Existing VoxShift page/browser helpers and DSP Lab own player and transport.
"""
from pathlib import Path
from importlib import util
import argparse
import json
import resource
import secrets
import shutil
import signal
import sys
import time
from dsp_lab import listening
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, toolchain, write_json

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OWN = REPO / "evidence/blocked-pitch/dropout42"
ROOT = REPO / "measurements/listening/component60-01"
PLAN = HERE / "STAGE_PLAN.json"
RESULT = OWN / "prediction60-completion-run02/result.json"
AUDIT = OWN / "prediction60-completion-independent-review01.json"
MANIFEST = REPO / "measurements/diagnostics/prediction60-run01/manifest.json"
HELPER = REPO / "research/listening-released53/stage53.py"
CHECKS = REPO / "research/listening-target58/checks53.mjs"
RESULT_SHA = "a00328b3f5edc7377137753be115c67d8ab331669a1cd68d89c521303ef7dd09"
AUDIT_SHA = "61aa00929194eb493f1d1591f045894346067e7dc4b203d035190840aa71e2d5"
COPY = (
    "This is a diagnostic comparison of two synthesized-voice components, not a full-plugin candidate. "
    "Both omit the original-signal remainder, so missing breaths or consonants are expected. "
    "Focus on pulsing rather than loudness. The only intended difference is the model-gain multiplier; "
    "voicing, table trajectory and Output gain are shared."
)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def helper_module():
    spec = util.spec_from_file_location("component60_existing_player_helpers", HELPER)
    module = util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def key_metadata(paths):
    # Stat only. Never open/hash an old or new answer key.
    return {str(path): dict(size=path.stat().st_size, mode=path.stat().st_mode,
                           mtime_ns=path.stat().st_mtime_ns, inode=path.stat().st_ino)
            for path in paths}


def prepare():
    need(not PLAN.exists() and not ROOT.exists(), "Fresh component plan/root required")
    need(sha256(RESULT) == RESULT_SHA and sha256(AUDIT) == AUDIT_SHA, "Audited completed artifacts required")
    result = json.loads(RESULT.read_text())
    audit = json.loads(AUDIT.read_text())
    need(result["all_invariants_passed"] and audit["passed"] and result["owned_workspace_removed"], "Successful result/audit/cleanup required")
    manifest = json.loads(MANIFEST.read_text())
    pairs = []
    for clip, frames in (("splice-04", 716160), ("splice-06", 1327104)):
        suffixes = ("literal2cd_periodic_at_output_gain", "derived_nonproduction_W_outModel_no_modelGain_at_output_gain")
        inputs = []
        for suffix in suffixes:
            name = clip + "__" + suffix + ".wav"
            matches = [item for item in manifest["files"] if Path(item["path"]).name == name]
            need(len(matches) == 1 and matches[0] in result["audio_exports"], "One audited input per component required")
            inputs.append(matches[0])
        pairs.append(dict(id=clip, frames=frames, rate=44100, inputs=inputs))
    checks = CHECKS.read_text()
    old = "document.body.textContent.includes('Both recordings use VoxShift')&&document.body.textContent.includes('Broader sound-quality and performance acceptance is pending')"
    new = "document.body.textContent.includes('diagnostic comparison of two synthesized-voice components')&&document.body.textContent.includes('missing breaths or consonants are expected')&&document.body.textContent.includes('Focus on pulsing rather than loudness')"
    need(checks.count(old) == 1, "One existing banner assertion site required")
    (HERE / "checks53.mjs").write_text(checks.replace(old, new, 1))
    sessions = sorted(path.resolve() for path in (REPO / "measurements/listening").glob("*/session") if path.is_dir())
    keys = [path.parent / "answer-key.json" for path in sessions]
    need(all(path.is_file() for path in keys), "All existing session keys must be preserved")
    plan = dict(schema="voxshift-component60-artifact-copy-plan-v1", status="prepared_no_audio_read_or_copy",
        recipe=identity(__file__), source_result=identity(RESULT), source_audit=identity(AUDIT), source_manifest=identity(MANIFEST),
        helper=identity(HELPER), checks=identity(HERE / "checks53.mjs"), listening_module=identity(listening.__file__),
        tools=toolchain(), pairs=pairs, private_root=str(ROOT), public_copy=COPY,
        protected_public_sessions=[str(path) for path in sessions], protected_key_metadata=key_metadata(keys),
        bounds=dict(stage_seconds=60, browser_seconds=60), captures=0, builds=0,
        policy="Byte-copy audited existing component WAVs; full prefixes/tails/framing, no conversion/crop/fade/normalization/fit",
        private_key="New system-entropy seed; answer key outside public session, mode0600, never read or hashed",
        retention="Keep four public component WAVs/player/private key until user finishes this diagnostic",
        excluded=["new render", "reference plugin", "device", "install", "restart", "network upload", "listening-key access", "full-plugin-candidate claim"])
    need(plan["tools"]["source_commit"] == "3160e600016fb92effabd4c3dd222598dac817c8", "Pinned tools316 required")
    write_json(PLAN, plan)
    print(json.dumps(identity(PLAN)))


def stage(report, plan, helper):
    need(not ROOT.exists() and ROOT.parent.resolve() == ROOT.parent, "Fresh nonsymlink component root required")
    pairs = []
    expected = {}
    for pair in plan["pairs"]:
        prepared = dict(id=pair["id"] + "/synthesized-voice-component-diagnostic")
        for side, item in zip(("first", "second"), pair["inputs"]):
            need(identity(item["path"]) == item, "Audited source WAV changed")
            audio = read_float32_stereo(item["path"], 44100)
            need(audio.shape == (pair["frames"], 2), "Complete original component duration required")
            expected[item["sha256"]] = (pair["frames"], helper.pcm(audio))
            prepared[side] = item["path"]
            prepared[side + "_sha256"] = item["sha256"]
            del audio
        pairs.append(prepared)
    need(len(expected) == 4, "Four distinct existing artifacts required")
    ROOT.mkdir(mode=0o700)
    report["owned_root_created"] = True
    report["prepared"] = listening.prepare_ab(pairs, ROOT / "session", answer_key=ROOT / "answer-key.json",
        seed=secrets.randbits(128), metadata=dict(purpose="Synthesized-voice component diagnostic only", normalization="none", offset_frames=0))
    page = ROOT / "session/index.html"
    html = page.read_text()
    marker = "<h1>Local A/B listening</h1>"
    need(html.count(marker) == 1, "One shared player banner site required")
    page.write_text(html.replace(marker, marker + "\n<p>" + COPY + "</p>", 1))
    for path in ROOT.rglob("*"):
        need(not path.is_symlink(), "Persistent symlinks prohibited")
        path.chmod(0o700 if path.is_dir() else 0o600)
    media = list((ROOT / "session/media").glob("*.wav"))
    need(len(media) == 4 and {sha256(path) for path in media} == set(expected), "Byte-preserved copied assets required")
    for path in media:
        frames, digest = expected[sha256(path)]
        audio = read_float32_stereo(path, 44100)
        need(audio.shape == (frames, 2) and helper.pcm(audio) == digest, "Full copied PCM differs")
        report["assets"].append(dict(file=identity(path), frames=frames))
        del audio
    key = ROOT / "answer-key.json"
    need(key.is_file() and key.stat().st_mode & 0o777 == 0o600 and not key.is_relative_to(ROOT / "session"), "Private0600 key required outside public tree")
    need(report["prepared"]["case_count"] == 2 and report["prepared"]["asset_count"] == 4, "Exactly two cases/four assets required")
    report.update(status="exact_four_assets_staged_pending_browser", captures=0, builds=0,
        full_frames_sorted=[716160, 1327104], key_never_read_or_hashed=True, component_diagnostic_only=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "stage", "browser"))
    parser.add_argument("--reviewed-plan-sha")
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--stage-receipt", type=Path)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode, "Use -I -B")
    if args.phase == "prepare":
        prepare()
        return
    need(sha256(PLAN) == args.reviewed_plan_sha, "Exact reviewed copy plan required")
    plan = json.loads(PLAN.read_text())
    for field in ("recipe", "source_result", "source_audit", "source_manifest", "helper", "checks", "listening_module"):
        need(identity(plan[field]["path"]) == plan[field], "Bound input changed: " + field)
    need(toolchain() == plan["tools"], "Bound tools changed")
    need(args.receipt and args.receipt.is_absolute() and args.receipt.is_relative_to(OWN) and not args.receipt.exists(), "Fresh absolute owned receipt required")
    helper = helper_module()
    before = {path: helper.files_state(Path(path)) for path in plan["protected_public_sessions"]}
    keys = [Path(path) for path in plan["protected_key_metadata"]]
    need(key_metadata(keys) == plan["protected_key_metadata"], "Old key metadata changed")
    report = dict(schema="voxshift-component60-listening-" + args.phase + "-v1", status="started", plan=identity(PLAN), assets=[],
        device_action=False, external_audio_transfer=False, audible_automated_playback=False, new_audio_render=False)
    started = time.monotonic()
    old_alarm = signal.getsignal(signal.SIGALRM)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    def expired(signum, frame):
        raise TimeoutError("Bounded component listening phase expired")
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(plan["bounds"][args.phase + "_seconds"])
    resource.setrlimit(resource.RLIMIT_CORE, (0, core[1]))
    try:
        if args.phase == "stage":
            stage(report, plan, helper)
        else:
            previous_state = helper.files_state
            helper.ROOT, helper.PLAN, helper.HERE = ROOT, PLAN, HERE
            helper.files_state = lambda base=ROOT / "session": previous_state(base)
            helper.browser(report, args)
    except BaseException as error:
        report.update(status="failed_component_copy_or_page", error_type=type(error).__name__, error=str(error))
        if args.phase == "stage" and report.get("owned_root_created"):
            shutil.rmtree(ROOT)
            report["failed_owned_root_removed"] = not ROOT.exists()
        raise
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_alarm)
        resource.setrlimit(resource.RLIMIT_CORE, core)
        if report.get("scratch"):
            report["scratch_removed"] = not Path(report["scratch"]).exists()
        report["old_public_sessions_unchanged"] = all(state == helper.files_state(Path(path)) for path, state in before.items())
        report["old_key_metadata_unchanged"] = key_metadata(keys) == plan["protected_key_metadata"]
        report["elapsed_seconds"] = time.monotonic() - started
        write_json(args.receipt, report)
        need(report["old_public_sessions_unchanged"] and report["old_key_metadata_unchanged"], "Protected session or key metadata changed")
    print(json.dumps(dict(phase=args.phase, status=report["status"], receipt=str(args.receipt), case_count=2, asset_count=4)))


if __name__ == "__main__":
    main()
