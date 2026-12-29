"""Source-only exact SDK mapping preparation; execution is paused for59.

This writes a prospective mapping/bridge plan without compiling, loading a
plugin, decoding audio or running DSP. The controlled candidate59 and its
followup execution plan must be reviewed separately before any such action.
"""
from pathlib import Path
import argparse,importlib.util,json,shutil,sys
from dsp_lab.provenance import sha256,toolchain,write_json

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OWN=ROOT/'evidence/blocked-pitch/dropout42'
PRIOR=OWN/'target-power58-natural-completion-plan04/plan.json'
PRIMARY=OWN/'target-power58-natural-analysis01/combined-report.json'
BASE='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'


def identity(path):
    p=Path(path).resolve();return dict(path=str(p),sha256=sha256(p),bytes=p.stat().st_size)


def require(ok,message):
    if not ok:raise ValueError(message)


def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    require(toolchain()['source_commit']=='3160e600016fb92effabd4c3dd222598dac817c8' and not toolchain().get('editable_install'),'Immutable tools316 required')
    p=json.loads(PRIOR.read_text());report=json.loads(PRIMARY.read_text())
    require(report['status']=='all48_cells96_checks_pass_scoped_exploratory_only','Retained primary scoped report required')
    inv=load(ROOT/'research/blocked-pitch/worker41/loading41.py','preset59_existing_inventory')
    require(p['baseline_inventory']['LowLatencyVoiceEngine.h']['sha256']==BASE and len(p['flags'])==32
        and p['runtime_source_commit']=='58b0d3df78611089b80d910fad3a3295360c69d2' and len(p['header_inventory'])==65,'Current baseline/full32/runtime58 closure required')
    require(inv.inventory(Path(p['source_snapshot']))==p['baseline_inventory'] and inv.inventory(Path(p['include']))==p['header_inventory'],'Frozen baseline/runtime changed')
    out=args.output.resolve();require(out.is_relative_to(OWN) and not out.exists(),'Fresh owned source-only mapping plan required');out.mkdir()
    freeze=out/'freeze';sdk=freeze/'sdk'
    for name in ('framework','scripts'):shutil.copytree(Path(p['base_sdk'])/name,sdk/name)
    shutil.copyfile(Path(p['base_sdk'])/'VERSION',sdk/'VERSION');project=sdk/'plugins/VoxShift';project.mkdir(parents=True)
    shutil.copytree(p['source_snapshot'],project/'src');shutil.copyfile(ROOT/'plugins/VoxShift/plugin.json',project/'plugin.json')
    include=freeze/'include';shutil.copytree(p['include'],include);probe=freeze/'sdk_controls.cpp';shutil.copyfile(HERE/'sdk_controls.cpp',probe)
    require(inv.inventory(project/'src')==p['baseline_inventory'] and inv.inventory(include)==p['header_inventory'],'Copied mapping closures differ')
    controls=[dict(id='factoryDrive15Mix55',factory_program=1,mix_override=None,requested_source_values=[-3,-12,-3,0,0,15,55,0]),
        dict(id='wetDrive15Mix100',factory_program=1,mix_override='100',requested_source_values=[-3,-12,-3,0,0,15,100,0])]
    plan=dict(schema='voxshift-exact-preset-sdk-control-preparation-v1',status='source_prepared_NO_execution_paused_for_candidate59',
        recipe=identity(__file__),probe=identity(probe),probe_origin=identity(HERE/'sdk_controls.cpp'),prior_plan=identity(PRIOR),primary_report=identity(PRIMARY),tools=toolchain(),
        sdk_snapshot=str(sdk),source_inventory=p['baseline_inventory'],support_inventory=p['support_inventory'],plugin_manifest=identity(project/'plugin.json'),
        include=str(include),runtime_source_commit=p['runtime_source_commit'],header_inventory=p['header_inventory'],flags=p['flags'],
        compiler=p['compiler'],compiler_system_include=p['compiler_system_include'],FP=p['FP'],profiles=controls,
        existing_ABI_helpers=dict(host=identity(sdk/'scripts/host-sim/host_sim.cpp'),framework=identity(sdk/'framework/mpc_plugin.h'),reference_pattern=identity(ROOT/'tests/rolling110_native_probe.cpp'),
            functions=['Plug','mpcLoad','disp','getParam','mpcPrepare','mpcClose','sdkDescribe'],ABI_copied=False,framework_edited=False),
        exact_mapping=dict(normalized='Actual AEffect.getParameter Float readback, both double-expanded17-digit JSON and rawuint32 bits',
            plain='Actual compiled plugin effVendorSpecific index0x4D506373/op3 intoFloat[14]; both17digit expandedFloat and rawuint32 bits',
            program='Select actual program1 Deep House; verify actual authored program values viaSDKdescription; wet profile changes onlyMix through existing effString2Parameter',
            rounding='No equality assumption between percent captions and inverse-mapped Float values; no six-digit dump values, Python normalization/pow or cross-FP physical comparison',
            peer_guard='All role metadata must exactly match the accepted SDK normalized/plain Float bits WITHIN each profile/FP',
            final_engine_context='Actual full SDK baseline PCM must match bare clean2cd observer complete PCM for each profile/FP/clip; readback alone does not establish final gain/drive/mix arithmetic'),
        future_execution=dict(shared_builder='dsp_lab.cpp.run_mpc_build targetnative; exact full32 and selectedruntime58-I/automatictools-isystem; separate production/off builds',
            library_count=2,mapping_queries=4,actual_SDK_full_PCM_bridges=8,
            full_followup_role_captures=48,bridge_captures_are_additional_not_replacement=True,
            shared_APIs=['dsp_lab.cpp.run_mpc_build','dsp_lab.hosts.render_float32','dsp_lab.workspace.audio_workspace','dsp_lab.workspace.run_case','dsp_lab.provenance'],
            proof='Existing heap_bridge41.Role/prove_dependencies; host probe require_sharedFalse and frozen SDK-only support, library exact58/65 runtime. No custom ctypes/ABI definitions.',
            controls_before_private_audio='Run four mapping-only probes first, bind exact bit vectors, then pass these vectors to standalone observer; query itself reads no stdin/audio',
            bounds='Later reviewed actual59 plan may allow<=600s combined, or separate<=300s profiles; this source-only plan grants no execution',
            descriptive_additions=['Every20ms entry direct OUTPUT peak/RMS/frame, both channels, same union of entries','Final partial10ms and50ms body-window counts and direct source/wet/output RMS/relative scalars, source-aligned and excluded from full-window gate'],
            required_candidate59='Freeze independent candidate59 source/contract first; preserve old58 failure. Require primary04/06 complete59PCM==58 before reusing primary/audition evidence; do not run known-failed58 followups.'),
        prohibited_now=['compile','native plugin load','mapping execution','audio decode','render','key access','device','install','restart','default or production edit'],
        retention='Source/code/plan identities only now. Future DSP Lab workspaces own libraries/probes/caches/audio/traces; retain scalar metadata/PCM hashes and clean all scratch.',
        no_measurement_or_quality_claim=True)
    shutil.copyfile(__file__,out/'prepare.used.py');write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))


if __name__=='__main__':main()
