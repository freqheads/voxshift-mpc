"""Synthetic/public policy tests; never render own or reference audio."""
import copy
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import phase_board_v3 as board


def rows(errors=None, delay=0.):
    errors = errors or [0.] * 20
    result = []
    for cid in board.CASE_IDS:
        baseline = cid.startswith('baseline-')
        phases = [0., 3.1, -3.1] + [0.] * 5 if baseline else [0., -3.1, 3.1] + [0.] * 5
        m = {'raw_phase_rad': phases, 'phase_reliable': [True] * 8}
        result.append({'id': cid, 'measurements': {'reference': copy.deepcopy(m), 'candidate': copy.deepcopy(m)}})
    i = 0
    for name in board.CONDITIONS:
        for f in board.FORMANTS:
            r = next(r for r in result if r['id'] == f'{name}-F{f:+d}')
            for h in (2, 3):
                r['measurements']['candidate']['raw_phase_rad'][h-1] += errors[i]
                i += 1
    for r in result:
        for h in range(8):
            r['measurements']['candidate']['raw_phase_rad'][h] += delay * (h + 1)
    return result


class MetricPolicy(unittest.TestCase):
    def test_all_twenty_and_mae_distinguished_from_rmse(self):
        errors = [.01] * 19 + [2.]
        s = board.contrast_score(rows(errors))
        self.assertTrue(s['rankable'])
        self.assertEqual(s['contrast_count'], 20)
        self.assertEqual(s['reliable_contrast_count'], 20)
        self.assertAlmostEqual(s['phase_mae_rad'], sum(errors) / 20, places=14)
        self.assertAlmostEqual(s['descriptive_phase_rmse_rad'], math.sqrt(sum(e*e for e in errors) / 20), places=14)
        self.assertEqual(len({c['id'] for c in s['contrasts']}), 20)

    def test_wrapping_and_processor_constant_delay_cancel(self):
        a = board.contrast_score(rows([.2] * 20))
        b = board.contrast_score(rows([.2] * 20, delay=1.9))
        self.assertAlmostEqual(a['phase_mae_rad'], .2, places=14)
        self.assertAlmostEqual(a['phase_mae_rad'], b['phase_mae_rad'], places=14)

    def test_one_unreliable_retains_row_and_blocks_every_score(self):
        r = rows()
        r[2]['measurements']['candidate']['phase_reliable'][1] = False
        s = board.contrast_score(r)
        self.assertFalse(s['rankable'])
        self.assertEqual(s['reliable_contrast_count'], 19)
        self.assertEqual(len(s['contrasts']), 20)
        self.assertIsNone(s['phase_mae_rad'])
        self.assertIsNone(s['descriptive_phase_rmse_rad'])
        self.assertEqual(next(c for c in s['contrasts'] if not c['reliable'])['raw_absolute_wrapped_error_rad'], 0.)

    def test_missing_or_bad_baseline_no_contrast_dropping(self):
        r = rows(); r[0]['measurements']['reference']['phase_reliable'][2] = False
        self.assertEqual(board.contrast_score(r)['reliable_contrast_count'], 15)
        r = rows(); del r[2]['measurements']['candidate']
        s = board.contrast_score(r)
        self.assertEqual(s['reliable_contrast_count'], 18)
        self.assertFalse(s['rankable'])
        self.assertEqual(len(s['contrasts']), 20)
        r = rows(); r[2]['measurements']['candidate']['raw_phase_rad'][1] = float('nan')
        self.assertFalse(board.contrast_score(r)['rankable'])

    def test_duplicate_and_extra_rejected(self):
        r = rows()
        with self.assertRaises(ValueError): board.contrast_score(r + [copy.deepcopy(r[0])])
        r[0]['id'] = 'extra'
        with self.assertRaises(ValueError): board.contrast_score(r)

    def test_absolute_and_relative_reliability_use_all_eight(self):
        t = np.arange(288000) / 48000
        y = sum(10**(level/20)*np.cos(2*np.pi*250*h*t) for h, level in ((1,-10),(2,-75),(3,-85),(8,-5)))
        m = board.measure(np.column_stack((y,y)).astype('float32'))
        self.assertEqual(m['phase_reliable'][:3], [True, False, False])
        self.assertTrue(m['phase_reliable'][7])
        self.assertEqual(board.measure(np.zeros((288000,2),dtype='float32'))['phase_reliable'], [False]*8)


class CapturePolicy(unittest.TestCase):
    def test_exact_frozen_and_summary_score_semantics_both_required(self):
        f = {'selection_score':'132 shifted natural cases, fixed-delay mixed change versus B088', 'other':'exact'}
        s = {'selection_score':'aggregate.shifted.fixed_delay.vs_B088.natural.mixed_score_db','other':'exact'}
        board.verify_development_freeze(s,f)
        for which in ('summary','freeze','other'):
            a,b = copy.deepcopy(s),copy.deepcopy(f)
            if which == 'summary': a['selection_score'] = 'substitute'
            elif which == 'freeze': b['selection_score'] = 'substitute'
            else: a['other'] = 'changed'
            with self.assertRaisesRegex(ValueError,'selection score differs'):
                board.verify_development_freeze(a,b)

    def test_full_dependency_inventory_and_tampered_dependency_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            dependency, compiler, backend, sdk = [root / n for n in ('dependency.py','compiler','backend','sdk.json')]
            for p in (dependency,compiler,backend,sdk): p.write_text('original')
            seal = {'dependency_files':[board.record(dependency)], 'records':[],
                    'compiler':{'compiler_path':str(compiler),'compiler_sha256':board.sha256(compiler),
                                'backend_path':str(backend),'backend_sha256':board.sha256(backend),
                                'sdk_settings':board.record(sdk)},
                    'framework_sha256':{},'sdk_sha256':{},'dsp_lab':board.toolchain()}
            p = root/'seal.json'; board.write_json(p,seal)
            with patch.object(board,'dependency_paths',return_value=[dependency]), patch.object(board,'bundle_hashes',return_value={}):
                bound = board.common_runtime(p)
                self.assertEqual(bound['dependency_count'],1)
                board.verify_common_runtime(bound)
                dependency.write_text('tampered')
                with self.assertRaisesRegex(ValueError,'Identity changed'):
                    board.verify_common_runtime(bound)
            dependency.write_text('original')
            with patch.object(board,'dependency_paths',return_value=[dependency,sdk]), patch.object(board,'bundle_hashes',return_value={}):
                with self.assertRaisesRegex(ValueError,'inventory differs'):
                    board.common_runtime(p)

    def test_incomplete_eighty_blocks_before_archive_access(self):
        with self.assertRaisesRegex(ValueError, 'All 80'):
            board.check_plan({'candidates':[{'candidate_id':'T005'}], 'all_80_complete':False})

    def test_subset_over_limit_or_duplicates_rejected(self):
        for ids in ([f'T{i:03d}' for i in range(17)], ['T005','T005']):
            with self.assertRaises(ValueError):
                board.check_plan({'candidates':[{'candidate_id':i} for i in ids], 'all_80_complete':True})

    def test_missing_or_wrong_authorization_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'freeze.json'; p.write_text('{}')
            frozen = {'phase_selection_plan': {'sha256':'p'}}
            for auth in ({}, {'status':'root_authorized_diagnostic_subset','phase_selection_plan_sha256':'wrong','diagnostic_freeze_sha256':board.sha256(p)}):
                with self.assertRaisesRegex(ValueError, 'Explicit root'):
                    board.authorize(frozen,p,auth)

    def test_no_repeat_existing_capture(self):
        with tempfile.TemporaryDirectory() as td:
            with patch.object(board, 'render_float32', side_effect=AssertionError('transport reached')):
                with self.assertRaises(FileExistsError): board.capture_case({}, {}, Path(td))

    def test_entire_workspace_preserved_for_baseexceptions(self):
        # Policy checks preserve unknown files and partial outputs before the
        # shared workspace exits. No host/transport implementation is copied.
        for error in (RuntimeError('synthetic transport failure'), KeyboardInterrupt(), SystemExit(4)):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td); source = np.zeros((288000,2),dtype='float32')
                def fail(command, audio):
                    scratch = Path(command[-1]).parent
                    (scratch/'unknown.partial').write_bytes(b'keep')
                    raise error
                with patch.object(board,'checked',return_value=Path('/synthetic/input')), patch.object(board,'read_float32_stereo',return_value=source), patch.object(board,'render_float32',side_effect=fail):
                    with self.assertRaises(type(error)):
                        board.capture_case({'binary':{},'identities':[]},{'input':{},'formant':3},root/'case')
                self.assertEqual((root/'case/unknown.partial').read_bytes(),b'keep')
                self.assertTrue((root/'case/failure.json').exists())

    def test_success_is_retained_then_second_read_and_never_repeated(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = np.zeros((288000,2),dtype='float32')
            inp = root/'input.wav'; board.wavfile.write(inp,48000,source)
            ref = root/'reference.wav'; board.wavfile.write(ref,48000,source)
            ref_manifest = root/'reference-manifest.json'
            board.write_json(ref_manifest, {'readback':{},'reported_latency_samples':2417})
            case = {'id':'baseline-F+3','formant':3,'input':board.record(inp),
                    'reference_audio':board.record(ref),'reference_manifest':board.record(ref_manifest),
                    'reference_readback':{},'reference_reported_latency_samples':2417,
                    'measurements':{'reference':board.measure(source)}}
            item = {'binary':board.record(inp), 'identities':[]}
            def success(command, audio):
                scratch = Path(command[-1]).parent
                (scratch/'unknown.keep').write_bytes(b'retain')
                board.write_json(command[-1], {'readback':{},'reported_latency_samples':2417})
                return source.copy()
            with patch.object(board,'render_float32',side_effect=success), patch.object(board,'validate_candidate_manifest'):
                row = board.capture_case(item,case,root/'case')
            self.assertEqual((root/'case/unknown.keep').read_bytes(),b'retain')
            self.assertTrue((root/'case/candidate.wav').exists())
            self.assertEqual(row['shape'],[288000,2])
            with patch.object(board,'validate_candidate_manifest'):
                self.assertTrue(board.second_read(item,case,row)['raw_components_equal'])
                changed = source.copy(); changed[150000,0] = .001
                board.wavfile.write(root/'case/candidate.wav',48000,changed)
                with self.assertRaisesRegex(ValueError,'Identity changed'):
                    board.second_read(item,case,row)
            self.assertTrue((root/'case/candidate.wav').exists())
            with patch.object(board,'render_float32',side_effect=AssertionError('second transport call')):
                with self.assertRaises(FileExistsError): board.capture_case(item,case,root/'case')


if __name__ == '__main__': unittest.main(verbosity=2)
