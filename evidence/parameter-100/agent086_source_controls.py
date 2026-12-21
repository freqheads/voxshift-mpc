"""Read-only P100 source/baseline/control attestation; renders no audio."""
from pathlib import Path
import hashlib,json,subprocess
from dsp_lab.provenance import sha256,write_json
root=Path(__file__).resolve().parents[2]
p=root/'evidence/parameter-100'
def read_verified(record):
 path=Path(record['path']);assert sha256(path)==record['sha256'];return json.loads(path.read_text())
def rec(path):return {'path':str(path),'sha256':sha256(path)}
base='a6bdc5ffb18e923c7a9c212cb7f3092525f8e3b9'
old=subprocess.check_output(['git','show',base+':plugins/VoxShift/src/VoiceEngine.h'],cwd=root)
current=(root/'plugins/VoxShift/src/VoiceEngine.h').read_bytes()
expected=old.replace(b'const int hi=std::min(250,int(sr_/(decimation_*65))),lo=',b'// Include the 65 Hz threshold crossing and its parabolic neighbour.\n        const int hi=std::min(250,int(std::ceil(sr_/(decimation_*65)))+1),lo=')
expected=expected.replace(b'if(tracker_.voiced&&c.mode){float note=69+12*std::log2(tracker_.hz/440);shift+=(c.mode==1?std::round(note):72)-note;}',b'// Robot holds MIDI 60 (middle C), then applies the Pitch offset.\n        if(tracker_.voiced&&c.mode){float note=69+12*std::log2(tracker_.hz/440);shift+=(c.mode==1?std::round(note):60)-note;}')
assert current==expected
entry=root/'plugins/VoxShift/src/VoxShift.cpp';oldentry=subprocess.check_output(['git','show',base+':plugins/VoxShift/src/VoxShift.cpp'],cwd=root)
assert entry.read_bytes()==oldentry
build=json.loads((p/'agent011-tracker-build.json').read_text())
records=[build['binary'],build['manifest'],*build['source_files'],*build['framework_files']]
for row in records:assert sha256(Path(row['path']))==row['sha256']
assert Path(build['source_files'][0]['path']).read_bytes()==current
assert Path(build['source_files'][1]['path']).read_bytes()==entry.read_bytes()
functional=json.loads((p/'agent011-production-functional.json').read_text())
assert functional['build']['sha256']==sha256(p/'agent011-tracker-build.json')
assert functional['binary_sha256']==build['binary']['sha256']
assert len(functional['checks'])==25 and all(x['passed'] for x in functional['checks'])
mode=json.loads((p/'agent043-corrected-mode-verification.json').read_text())
report={'schema':'voxshift-p100-source-controls-review-v1','status':'complete_read_only_source_attestation','base_commit':base,'current_header_sha256':sha256(root/'plugins/VoxShift/src/VoiceEngine.h'),'entry_unchanged_from_base':True,'exact_header_derivation_matches':True,'executable_changes':['Tracker maximum lag floor -> ceil+1 to include 65Hz threshold crossing and parabolic neighbour','Robot target MIDI72 -> MIDI60; existing Pitch offset preserved'],'controls_unchanged':['IDs/order/ranges','parameter count','program indices/values','state serialization','Transpose equation','Quantize nearest-note-then-Pitch equation','Formant ratio exp2(semitones/12)','Link nominal Pitch offset','Drive law','Mix law','Output law','Bypass law','latency constant'],'verified_build_file_records':len(records),'source_exact_compiled_binary':build['binary'],'functional_evidence':rec(p/'agent011-production-functional.json'),'functional_checks_recorded_passed':25,'mode_evidence':rec(p/'agent043-corrected-mode-verification.json'),'own_script':rec(Path(__file__)),'new_audio_renders':0,'new_test_runs':0,'new_vendor_access':0,'heldout_access':False,'findings':['Factory program Robot C5 is an intentionally retained compatibility name at index5, documented by agent080; its vector has Output=-3dB and Pitch=0, so current target is MIDI60/C4.'],'limitations':['Verified existing functional report is evidence of its recorded execution; checks were not repeated.','65Hz tracker inclusion does not prove continuous eligibility/performance of the experimental grain engine.','Mode pitch evidence has unresolved fundamental families that must remain unresolved.','Native source/build checks do not establish actual MPC touch behavior, listening acceptance, hardware or reference identity.']}
write_json(p/'agent086-source-controls.json',report)
(p/'agent086-source-controls.md').write_text('''# P100 source and control audit\n\nCurrent `VoiceEngine.h` is exactly the base header plus two declared executable changes and their comments: the 65 Hz tracker search uses ceil+1, and Robot targets MIDI 60 before the existing Pitch offset. `VoxShift.cpp` is byte-identical to the base. IDs, order, ranges, programs, state, and the other control equations remain unchanged.\n\nThe C011 compiled source matches the current header/entry byte-for-byte. Its binary, manifest, all source and framework records hash-verify. The existing functional report binds the same build and records all 25 checks passed; this audit did not repeat audio or tests.\n\nThe factory program/choice name **Robot C5** is deliberately retained for compatibility at index 5, as already documented by agent080. Its values use Output=-3 dB and Pitch=0; the actual current Robot anchor is therefore MIDI 60 (C4). The compatibility name is not the actual target-note specification. This audit edits no production source.\n\nThe tracker endpoint fix is not a complete experimental-grain qualification. Unresolved mode-family rows, reference spectral/level gaps, native CPU/rates/automation, listening and MPC touch behavior remain separate acceptance questions.\n''')
print(json.dumps({'status':report['status'],'verified_file_records':len(records),'functional_checks':25}))
