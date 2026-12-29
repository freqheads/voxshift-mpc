"""VoxShift's fixed rejection screen for the verified-family proposal.

The ordinary tracker71 metrics and tracker74 fixtures remain immutable. DSP
Lab owns subprocesses, temporary workspaces, hashing and atomic reports. This
adapter declares only the source roles, voice-policy gates and archival links.
It is not a renderer, deadline benchmark or hardware test.
"""
from pathlib import Path
import argparse
import hashlib
import json
import resource
import shutil
import signal
import sys
import time

import numpy as np
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWN = ROOT / 'evidence/adaptive75'
PARENT_PLAN = ROOT / 'evidence/adaptive74/qualification-plan03/plan.json'
PARENT_RESULT = ROOT / 'evidence/adaptive74/qualification-run02/result.json'
PARENT_SHA = 'dc948b9f85ad1fda5db66a38cccecc5998154cb17b0d1d4b590da105fe010dd4'
PARENT_PLAN_SHA = '929dcb16049cafd613bb586eb834af094205a312f94aca3279ba807867c8275a'
BASE_RUNTIME = '58b0d3df78611089b80d910fad3a3295360c69d2'
PARABOLIC_RUNTIME = '3160e600016fb92effabd4c3dd222598dac817c8'
MACRO = 'VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD'
EXT = 'VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION'
FOCUS = (
    'weak-F0-dominant-H4-110', 'weak110-H4-fs48000-phase0',
    'weak110-H4-fs48000-phase0.37', 'missing-H2-H3-110',
    'pure-H4-physical440', 'pure-440-fs48000-phase0.37',
    'pure400-fs44100-phase0.37',
    'pure-fractional-n80-phi0of1-fs48000-phase0.37',
    'pure-fractional-n80-phi1of8-fs48000-phase0.37',
    'weak110-to-pure440-noise0-fs44100-phase0.37',
    'weak110-to-pure440-noise0.001-fs44100-phase0.37',
    'true-octave-110-220-110-fs44100-phase0.37',
    'AM220-23Hz-fs44100-phase0.37', 'noise-only', 'silence',
    'pure-1000-fs44100-phase0', 'pure-1000-fs48000-phase0')
ROLES = (dict(id='baseline', project='baseline', extension=0, guard=0),
         dict(id='OFF', project='candidate', extension=1, guard=0),
         dict(id='ON', project='candidate', extension=1, guard=1))


def load(path, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def need(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def modules():
    previous = load(ROOT/'research/adaptive74/qualify74.py', 'qualification75_existing74')
    tracker, old, fixtures, metrics, infrastructure, nulls, gaps, adapter = previous.modules()
    observer = load(HERE/'observer75.py', 'qualification75_observer')
    audit = load(HERE/'audit75.py','qualification75_guard_audit')
    return previous, tracker, fixtures, metrics, infrastructure, nulls, gaps, observer, audit


def prepare(args):
    previous, tracker, fixtures, metrics, m, nulls, gaps, observer, audit = modules()
    need(toolchain()['source_commit'] == tracker.TOOLS, 'Exact tools316 interpreter required')
    need(sha256(PARENT_RESULT) == PARENT_SHA and sha256(PARENT_PLAN) == PARENT_PLAN_SHA, 'Sealed complete74 plan/result changed')
    parent = json.loads(PARENT_PLAN.read_text())
    result = json.loads(PARENT_RESULT.read_text())
    need(result['complete_cohort'] and result['captures_completed'] == 924, 'All74 failures must remain retained')
    need((HERE/'probe75.cpp').read_text() == observer.build(), 'Exact metadata-only observer derivation required')
    source_plan = json.loads((HERE/'source-plan.json').read_text())
    need(source_plan['candidate']['sha256'] == sha256(HERE/'src/AdaptiveVoiceTracker.h'), 'Reviewed candidate identity changed')
    for key in ('baseline','candidate','patch','hypothesis','API','observer','probe'):
        row = source_plan[key]
        need(sha256(ROOT/row['path']) == row['sha256'] and (ROOT/row['path']).stat().st_size == row['bytes'],
             'Source record changed: '+key)
    installs = json.loads(args.shared_install.read_text())
    need(installs['base']['toolchain']['source_commit'] == BASE_RUNTIME
         and not installs['base']['toolchain'].get('editable_install'), 'Fresh published58 base required')
    helper_commit = installs['extension']['toolchain']['source_commit']
    need(len(helper_commit) == 40 and not installs['extension']['toolchain'].get('editable_install'),
         'Fresh immutable published helper installation required')
    base_include = Path(installs['base']['include'])
    base_inventory = m['inv'].inventory(base_include)
    historical_extra = 'dsp_lab/runtime_parabolic_minimum.hpp'
    need(len(base_inventory) == 64 and set(parent['header_inventory'])-set(base_inventory) == {historical_extra}
         and all(parent['header_inventory'][key] == value for key,value in base_inventory.items()), 'Published58 base64 must match historical effective inventory')
    need(installs['parabolic']['toolchain']['source_commit'] == PARABOLIC_RUNTIME
         and not installs['parabolic']['toolchain'].get('editable_install'), 'Fresh published316 parabolic origin required')
    parabolic = Path(installs['parabolic']['include'])/historical_extra
    need(identity(parabolic) == installs['parabolic']['header'] and
         parent['header_inventory'][historical_extra] == {key:identity(parabolic)[key] for key in ('sha256','bytes')},
         'Published316 must reproduce historical parabolic header exactly')
    helper = Path(installs['extension']['include'])/'dsp_lab/runtime_period_residual.hpp'
    need(identity(helper) == installs['extension']['header'], 'Installed shared helper changed')
    entries = previous.entries(fixtures, nulls)
    generated = [(module, spec, module.generate(spec)[2]) for module, spec in entries]
    need([row[2] for row in generated] == parent['fixtures'], 'All154 frozen source/truth recipes changed')
    selected = generated if args.cohort == 'full' else [next(row for row in generated if row[2]['id'] == name) for name in FOCUS]
    need(len(selected) == (154 if args.cohort == 'full' else 17), 'Fixed cohort changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh owned75 plan path required')
    out.mkdir(parents=True)
    include = out/'freeze/include'
    shutil.copytree(base_include, include)
    shutil.copyfile(parabolic,include/historical_extra)
    need(m['inv'].inventory(include) == parent['header_inventory'], 'Historical65 effective headers not exactly reconstructed')
    need(not (include/'dsp_lab/runtime_period_residual.hpp').exists(), 'Helper must be strictly additive to58')
    shutil.copyfile(helper, include/'dsp_lab/runtime_period_residual.hpp')
    headers = m['inv'].inventory(include)
    need(set(headers)-set(parent['header_inventory']) == {'dsp_lab/runtime_period_residual.hpp'}
         and all(headers[key] == value for key, value in parent['header_inventory'].items()), 'Only new std-only helper may augment58')
    origins = {key: dict(commit=BASE_RUNTIME, **value) for key, value in base_inventory.items()}
    origins[historical_extra] = dict(commit=PARABOLIC_RUNTIME,**parent['header_inventory'][historical_extra])
    origins['dsp_lab/runtime_period_residual.hpp'] = dict(commit=helper_commit, **headers['dsp_lab/runtime_period_residual.hpp'])
    manifest = out/'header-origins.json'
    write_json(manifest, dict(schema='voxshift75-explicit-shared-header-composition-v1', headers=origins,
        whole_tree_published_commit=None, base_commit=BASE_RUNTIME,
        historical_parabolic_commit=PARABOLIC_RUNTIME,additive_helper_commit=helper_commit))
    projects = {}
    for name, header in (('baseline', ROOT/'research/adaptive71/src/AdaptiveVoiceTracker.h'),
                         ('candidate', HERE/'src/AdaptiveVoiceTracker.h')):
        source = out/'freeze'/name
        shutil.copytree(ROOT/tracker.SOURCE, source)
        shutil.copyfile(header, source/'AdaptiveVoiceTracker.h')
        projects[name] = dict(source=str(source), inventory=m['inv'].inventory(source))
    need(projects['baseline']['inventory'] == parent['projects']['baseline']['inventory'], 'Literal71 inventory changed')
    need([key for key in projects['baseline']['inventory'] if projects['baseline']['inventory'][key] != projects['candidate']['inventory'].get(key)] == ['AdaptiveVoiceTracker.h']
         and projects['baseline']['inventory'].keys() == projects['candidate']['inventory'].keys(), 'Only isolated75 tracker header may differ')
    bindings = []
    for pointer in result['cases']:
        if pointer['id'] not in {row[2]['id'] for row in selected}:
            continue
        need(identity(pointer['case_file']) == pointer['case_identity'], 'Sealed74 case changed')
        case = json.loads(Path(pointer['case_file']).read_text())
        bindings.append(dict(id=case['id'], FP=case['FP'], case=pointer['case_identity'],
            baseline={key:case['roles'][0][key] for key in ('complete_fullfield_sha256','complete_curve_sha256')},
            OFF={key:case['roles'][2][key] for key in ('complete_fullfield_sha256','complete_curve_sha256')}))
    need(len(bindings) == 2*len(selected) and len({(row['id'],row['FP']) for row in bindings}) == len(bindings), 'Every case/FP bridge required exactly once')
    inputs = [Path(__file__), HERE/'observer75.py', HERE/'probe75.cpp', HERE/'HYPOTHESIS.md',
        HERE/'AdaptiveVoiceTracker.h.patch', HERE/'src/AdaptiveVoiceTracker.h', HERE/'source-plan.json',
        HERE/'audit75.py',HERE/'test_audit75.py',HERE/'test_observer75.py',args.shared_install,
        helper, parabolic, manifest, PARENT_PLAN, PARENT_RESULT, *[Path(row['case']['path']) for row in bindings],
        *[Path(row['path']) for row in parent['inputs']]]
    plan = dict(schema='voxshift-verified-family75-rejection-plan-v1', status='prepared_no_compile_or_capture',
        cohort=args.cohort, recipe=identity(__file__), inputs=[identity(path) for path in dict.fromkeys(inputs)],
        tools=toolchain(), compiler=parent['compiler'], system_include=parent['system_include'],
        projects=projects, framework=parent['framework'], support_inventory=parent['support_inventory'],
        include=str(include), header_inventory=headers, header_origins=identity(manifest),
        shared_composition_id='composition:'+sha256(manifest), whole_tree_published_commit=None,
        base_runtime_commit=BASE_RUNTIME,historical_parabolic_commit=PARABOLIC_RUNTIME,
        additive_helper_commit=helper_commit, shared_install=installs,
        historical_origin_correction=installs['historical_origin_correction'],
        flags=parent['flags'], FP=parent['FP'], roles=list(ROLES), fixtures=[row[2] for row in selected],
        parent_bindings=bindings, columns=parent['columns'], builds=6, captures=len(selected)*6,
        case_FP_cells=len(selected)*2, observer=identity(HERE/'probe75.cpp'), block=128,
        unexecuted_initial_focused_design=list(FOCUS) if args.cohort=='full' else None,
        policy=dict(reference_feed='Actual70Hz–15kHz filtered mono analysis; age1=current tick after write',
            guard='Only one original71/74 proposal; derived shortT=longT/round(longT/earliestT), m2..8. Restore whole earliest selection on refusal/veto.',
            reader='Shared16tap256phase sinc, cutoff1,linearphase interpolation,32distinct integer reference ages; all actual taps written; no padded support.',
            threshold='Es>1e-6 AND Es>4*El with same2*referenceEnergy denominator. Prospective heuristic, no physical uncertainty certificate; no postcapture tuning.',
            sparse_reference_energy='E>32*1e-10 on the32 selected references; a distinct sparse-support1e-5RMS gate, not identical to full-windowYIN energy.',
            proposal_clock_limit='Guard can reject a71/74proposal but cannot advance the first74proposal; inherited32confirmed-unavailable frames may remain and remain a failed gate.',
            output_queue_samples=0, additional_pitch_readiness_samples=0),
        protocol=['baseline71 matches sealed74baseline complete227trace/curves',
            '75OFF matches sealed74ON complete227trace/curves',
            '75ON protectedraw/reference/clocks/completecurves and original6 counters exact to71',
            'Original74 proposal13 counters exact toOFF;75 finalproposals=accepted+vetoed+refused',
            'ActualON/OFF changed-publications equal vetoed+refused, restoredtooriginalearliest',
            'Zero-veto/refusal ON complete227trace exact toOFF',
            'JSONL records everyproposal, with actualscore/disposition/period/readcount/supportclock correspondence'],
        quality=['Five-stream wholetransport perframe newlywrong/lostcorrect/invalid/inactive availability and finite-event response gates vsBOTH71and74',
            'Absolute pure-null selected+confirmed nonzero correct andzero wrong/invalid body; inherited errors remainfalse',
            'Truth-active selected/confirmed gaps total/max andbody unavailable counts do not increase vsBOTH71and74; coldprefix/tail separate',
            'Focused17 is rejectiononly; all154/bothFP mandatory before trackerqualification; no renderer/CPU/promotion inference'],
        bounds=dict(whole_seconds=1200 if args.cohort=='full' else 600, compile_seconds=90, capture_seconds=30, serial=True),
        renderer=False, private_audio=False, device=False, CPU_timing=False, production_edited=False)
    write_json(out/'plan.json', plan)
    print(json.dumps(identity(out/'plan.json')))


def execute(args):
    need(sha256(args.plan) == args.reviewed_plan_sha, 'Exact reviewed75 plan required')
    p = json.loads(args.plan.read_text())
    need(p['recipe'] == identity(__file__) and p['tools'] == toolchain(), 'Bound recipe/tools changed')
    for item in p['inputs']+[p['compiler']]:
        need(identity(item['path']) == item, 'Bound input changed: '+item['path'])
    previous, tracker, fixtures, metrics, m, nulls, gaps, observer, audit = modules()
    need(p['roles'] == list(ROLES) and p['builds'] == 6 and p['captures'] == len(p['fixtures'])*6
         and p['case_FP_cells'] == len(p['fixtures'])*2 and len(p['FP']) == 2
         and [row['id'] for row in p['FP']] == ['production','off'], 'Fixed role/FP/capture contract changed')
    for project in p['projects'].values():
        need(m['inv'].inventory(Path(project['source'])) == project['inventory'], 'Frozen project changed')
    need(m['inv'].inventory(Path(p['include'])) == p['header_inventory'], 'Frozen explicit header composition changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh owned75 result directory required')
    out.mkdir(parents=True)
    report = dict(schema='voxshift-verified-family75-rejection-result-v1', status='started', plan=identity(args.plan),
        builds=[], CPP=[], cases=[], checks=[], failures=[], captures_started=0, captures_completed=0,
        production_acceptance=False, CPU_timing=False, device=False, renderer=False, private_audio=False)
    save = lambda: write_json(out/'result.json', report)
    def check(ok, label, critical=False, **context):
        row = dict(passed=bool(ok), label=label, critical=critical, **context)
        report['checks'].append(row)
        if not ok:
            report['failures'].append(row)
        save()
        if critical:
            need(ok, label)
    started = time.monotonic()
    deadline = started+p['bounds']['whole_seconds']
    old_alarm = signal.getsignal(signal.SIGALRM)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    work = None
    maps = []
    def expire(signum, frame):
        raise TimeoutError('Declared75 whole-run bound exhausted')
    def remaining(limit):
        left = deadline-time.monotonic()-2.
        need(left > 0., 'Declared75 whole-run bound exhausted')
        return min(float(limit), left)
    signal.signal(signal.SIGALRM, expire)
    signal.alarm(p['bounds']['whole_seconds'])
    resource.setrlimit(resource.RLIMIT_CORE, (0,core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            projects = {}
            for name, project in p['projects'].items():
                sdk = work/name
                shutil.copytree(project['source'], sdk/tracker.SOURCE)
                shutil.copytree(p['framework'], sdk/'framework')
                need(m['inv'].inventory(sdk/tracker.SOURCE) == project['inventory']
                     and m['inv'].inventory(sdk/'framework') == p['support_inventory']['framework'], 'Exported source/support changed')
                projects[name] = sdk
            shutil.copytree(p['include'],work/'include')
            probe = work/'probe75.cpp'
            shutil.copyfile(p['observer']['path'],probe)
            cached = {(row['id'],row['FP']):row for row in p['parent_bindings']}
            all_entries = {module.generate(spec)[2]['id']:(module,spec) for module,spec in previous.entries(fixtures,nulls)}
            for fp in p['FP']:
                binaries = {}
                for role in ROLES:
                    sdk = projects[role['project']]
                    name = fp['id']+'-'+role['id']
                    common = [p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',
                        *p['flags'],*fp['flags'],'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                        '-isystem',p['system_include'],'-I'+str(sdk/tracker.SOURCE),
                        '-I'+str(sdk/'framework'),'-I'+str(work/'include'),'-D'+tracker.MACRO+'=1','-D'+EXT+'='+str(role['extension'])]
                    if role['id'] == 'OFF':
                        preprocessed = []
                        for label, selector in (('omitted',None),('OFF',0),('invalid2',2),('missingHD',1),('missingEXT',1)):
                            prefix = [flag for flag in common if not (label=='missingHD' and flag.startswith('-D'+tracker.MACRO+'='))
                                      and not (label=='missingEXT' and flag.startswith('-D'+EXT+'='))]
                            if label=='missingHD':
                                prefix += ['-D'+tracker.MACRO+'=0']
                            if label=='missingEXT':
                                prefix += ['-D'+EXT+'=0']
                            invalid = label in ('invalid2','missingHD','missingEXT')
                            argv = prefix+([] if selector is None else ['-D'+MACRO+'='+str(selector)])+(['-fsyntax-only'] if invalid else ['-E','-P'])+[str(probe)]
                            child = run_case(argv,capture_output=True,text=True,timeout=remaining(20))
                            report['CPP'].append(dict(FP=fp['id'],role=label,returncode=child.returncode,
                                stdout_sha256=hashlib.sha256(child.stdout.encode()).hexdigest(),stderr=child.stderr))
                            if invalid:
                                expected = 'Verified_family_guard_requires_'+('0_or_1' if label=='invalid2' else 'harmonic_distinctiveness_1_and_refined_extension_1')
                                check(child.returncode != 0 and expected in child.stderr,'Invalid guard selector/scope rejected',True,FP=fp['id'],scope=label)
                            else:
                                child.check_returncode()
                                preprocessed.append(report['CPP'][-1]['stdout_sha256'])
                        check(preprocessed[0] == preprocessed[1],'Omitted/explicitguard0 preprocessedTU exact',True,FP=fp['id'])
                    binary = work/name
                    dep = out/(name+'.d')
                    flags = [*p['flags'],*fp['flags'],'-D'+tracker.MACRO+'=1','-D'+EXT+'='+str(role['extension']),'-D'+MACRO+'='+str(role['guard'])]
                    argv = common+['-D'+MACRO+'='+str(role['guard']),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row = dict(id=name,argv=argv)
                    report['builds'].append(row)
                    save()
                    child = run_case(argv,capture_output=True,text=True,timeout=remaining(90))
                    row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                    save()
                    child.check_returncode()
                    binding = m['dependencies'].Role(name,sdk,work/'include',p['shared_composition_id'],tuple(flags),
                        p['projects'][role['project']]['inventory'],p['header_inventory'],p['support_inventory'])
                    row.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}))
                    binaries[role['id']] = binary
                    save()
                for recipe in p['fixtures']:
                    module,spec = all_entries[recipe['id']]
                    audio,truth,actual = module.generate(spec)
                    need(actual == recipe,'Frozen input/truth changed')
                    context = dict(id=recipe['id'],FP=fp['id'])
                    case = dict(**context,input=recipe,roles=[])
                    case_path = out/(fp['id']+'-'+recipe['id']+'.json')
                    pointer = dict(**context,case_file=str(case_path))
                    report['cases'].append(pointer)
                    with audio_workspace() as scratch:
                        pointer['owned_workspace'] = str(scratch)
                        baseline = off = None
                        for role in ROLES:
                            trace,curve,guard = [scratch/(role['id']+suffix) for suffix in ('.f64','.curves','.guard.jsonl')]
                            argv = [str(binaries[role['id']]),str(recipe['rate']),'128',str(trace),str(curve),str(guard)]
                            report['captures_started'] += 1
                            report['active_capture'] = dict(**context,role=role['id'])
                            save()
                            child = run_case(argv,input=audio.tobytes(order='C'),capture_output=True,timeout=remaining(30))
                            need(child.returncode == 0,'Tracker child failure: '+child.stderr.decode(errors='replace'))
                            meta = json.loads(child.stdout)
                            report['captures_completed'] += 1
                            columns = meta['columns']
                            check(meta['schema'] == 'voxshift-adaptive71-tracker-only-v1'
                                and meta['extension_schema'] == 'voxshift-adaptive74-metadata-v1'
                                and meta['guard_schema'] == 'voxshift-adaptive75-metadata-v1'
                                and columns == p['columns'] and len(columns) == 227 and meta['frames'] == len(audio)
                                and meta['rate'] == recipe['rate'] and meta['block'] == 128
                                and not meta['truth_input'] and not meta['renderer_called'] and not meta['CPU_timing']
                                and meta['actual_engine_Section'] and meta['stable_energy_reference']
                                and meta['prefer_stable_YIN_on_crossing_conflict'] and meta['RNE_each_callback']
                                and meta['selector'] == 1 and meta['analysis_band_hz'] == [70,15000]
                                and meta['guard_selector'] == role['guard'] and meta['extension_selector'] == role['extension']
                                and trace.stat().st_size == len(audio)*227*8
                                and curve.stat().st_size == meta['curve_records']*(24+(meta['maximum_lag']+2)*8)
                                and meta['complete_curve_queries'] == meta['curve_records']*(meta['maximum_lag']+2),
                                'Complete227fields/curves and exact selectors',True,role=role['id'],**context)
                            matrix = np.memmap(trace,dtype='=f8',mode='r',shape=(len(audio),227))
                            maps.append(matrix)
                            ix = {name:i for i,name in enumerate(columns)}
                            check(np.array_equal(matrix[:,ix['frame']],np.arange(len(audio))) and np.array_equal(matrix[:,ix['samples_seen']],np.arange(1,len(audio)+1)),
                                'Complete chronological tracker clocks',True,role=role['id'],**context)
                            row = dict(role=role['id'],metadata=meta,complete_fullfield_sha256=sha256(trace),complete_curve_sha256=sha256(curve),
                                guard_payload_sha256=sha256(guard),guard_payload_bytes=guard.stat().st_size,
                                protected_sha256=m['hashes'].trace_hash(matrix,[ix[name] for name in tracker.protected_columns(columns)]))
                            row['quality'] = metrics.summarize(matrix,columns,truth,recipe)
                            row['gaps'] = previous.gap_summary(matrix,columns,truth,recipe,gaps)
                            row['absolute_pure_null'] = previous.null_absolute(row['quality'],recipe)
                            row['original_stage_gate'] = tracker.diagnostic_checks(matrix,columns,meta,1)
                            check(row['original_stage_gate']['passed'],'Originalstage counters/reset/publication contract',True,role=role['id'],**context)
                            case['roles'].append(row)
                            if role['id'] in ('baseline','OFF'):
                                expected = cached[(recipe['id'],fp['id'])][role['id']]
                                check(all(row[key] == value for key,value in expected.items()),'Exact sealed74 trace/curve bridge',True,role=role['id'],**context)
                                check(guard.stat().st_size == 0,'No guard observer records when disabled',True,role=role['id'],**context)
                                check(all(value==0 for value in meta['guard_diagnostics'].values())
                                    and meta['guard_period_multiple_proposals'] == [0]*7
                                    and meta['guard_initial_reset_zero'] and meta['guard_final_reset_zero'],
                                    'Disabled guard metadata/reset allzero',True,role=role['id'],**context)
                                if role['id'] == 'baseline':
                                    baseline = matrix
                                else:
                                    off = matrix
                            else:
                                check(row['protected_sha256'] == case['roles'][0]['protected_sha256'] and row['complete_curve_sha256'] == case['roles'][0]['complete_curve_sha256'],
                                    'ON protected rawprovider/reference/clocks/fullcurves exact',True,**context)
                                row['guard_gate'] = audit.audit(guard,matrix,off,columns,meta,recipe)
                                check(row['guard_gate']['passed'],'Guard publication/score/support/finalaccounting contract',True,**context)
                                check(meta['extension_diagnostics'] == case['roles'][1]['metadata']['extension_diagnostics']
                                    and np.array_equal(matrix[:,[ix['harmonic_'+name] for name in meta['diagnostics']]],baseline[:,[ix['harmonic_'+name] for name in meta['diagnostics']]]),
                                    'Original6 perframe and74proposal13 final exact',True,**context)
                                if row['guard_gate']['changed_publications'] == 0:
                                    check(row['complete_fullfield_sha256'] == case['roles'][1]['complete_fullfield_sha256'],'No-veto guard whole227trace exact',True,**context)
                                for name,before in (('baseline',baseline),('OFF',off)):
                                    joint = metrics.joint_compare(before,matrix,columns,truth,recipe)
                                    case['joint_vs_'+name] = joint
                                    check(joint['passed'],'Wholetransport five-stream accuracy/response vs'+name,**context)
                                check(row['absolute_pure_null']['passed'],'Absolute physicalpure-null gate',**context)
                                gap_checks = {}
                                for comparison,before_row in (('baseline',case['roles'][0]),('OFF',case['roles'][1])):
                                    for name in ('selected','confirmed'):
                                        before,after = (r['gaps'][name]['truth_active_quality'] for r in (before_row,row))
                                        for field in ('gap_total_frames','gap_maximum_frames','body_truth_active_unavailable_frames'):
                                            gap_checks[comparison+'_'+name+'_'+field] = after[field] <= before[field]
                                case['gap_gate'] = dict(passed=all(gap_checks.values()),checks=gap_checks)
                                check(case['gap_gate']['passed'],'Truth-active gaps andunavailable do not increase vsBOTH71and74',**context)
                            write_json(case_path,case)
                            save()
                        for matrix in (baseline,off,matrix):
                            matrix._mmap.close()
                            maps = [item for item in maps if item is not matrix]
                    pointer.update(owned_workspace_removed=not scratch.exists(),case_identity=identity(case_path))
                    report['active_capture'] = None
                    save()
            need(report['captures_completed'] == p['captures'] and len(report['cases']) == p['case_FP_cells'],'Fixed75 cohort incomplete')
            for item in p['inputs']:
                need(identity(item['path']) == item,'Bound input changed during execution')
            report.update(status='complete_fixed_rejection_screen_all_failures_retained',complete_cohort=True,
                passed=not report['failures'],tracker_qualification=False,
                full154_required=p['cohort']!='full',later_gates=['RendererPCM','Vocal/listening','MPC/concurrent callback deadlines','Production'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,complete_cohort=False,error_type=type(error).__name__,error=str(error))
        raise
    finally:
        for matrix in maps:
            if getattr(matrix,'_mmap',None) and not matrix._mmap.closed:
                matrix._mmap.close()
        signal.alarm(0)
        signal.signal(signal.SIGALRM,old_alarm)
        resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists())
        save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase',required=True)
    q = sub.add_parser('prepare')
    q.add_argument('--cohort',choices=['focused','full'],default='full')
    q.add_argument('--shared-install',type=Path,required=True)
    q.add_argument('--output',type=Path,required=True)
    q = sub.add_parser('execute')
    q.add_argument('--plan',type=Path,required=True)
    q.add_argument('--reviewed-plan-sha',required=True)
    q.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__ == '__main__':
    main()
