"""Offline regression tests for paid-call cancellation and experiment/result integrity."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import analyze
import make_rating_sheets
import qa_check
import response_score
import run_aie
from aie_lib import execution
from aie_lib.clients import FatalAPIError, MockClient, ModelReply, RetryableAPIError
from aie_lib.io_utils import JsonlWriter, latest_by_key, load_config, read_jsonl, run_dir, write_json
from aie_lib.rubric import load_rubric
from aie_lib.runs import load_responses, run_lock, validate_human_sample, validate_run


class RunTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.config = load_config(ROOT / 'aie_config.mock.json')
        self.config.update(output_dir=str(self.directory / 'runs'), repeats=2, workers=1)
        prompts = json.loads((ROOT / 'data/prompts.json').read_text(encoding='utf-8'))['prompts']
        selected = [next(p for p in prompts if p['prompt_class'] == cls)
                    for cls in ('tricky', 'positive_control', 'negative_control')]
        self.prompts = self.directory / 'prompts.json'
        write_json(self.prompts, {'prompts': selected})
        self.config['prompts_file'] = str(self.prompts)
        self.path = self.directory / 'config.json'
        self.save_config()
        self.rubric = load_rubric(ROOT / self.config['rubric_file'])

    def save_config(self):
        write_json(self.path, {k: v for k, v in self.config.items() if not k.startswith('_')})

    def command(self, module, *args):
        with patch.object(sys, 'argv', [module.__name__, '--config', str(self.path), *args]), \
                contextlib.redirect_stdout(io.StringIO()):
            module.main()

    def collect(self, *args):
        self.command(run_aie, *args)
        return self.directory / 'runs' / 'run_1'

    def grade(self, out):
        self.command(response_score, '--run-name', out.name)

    def manifest(self, out):
        return json.loads((out / 'manifest.json').read_text())

    def test_repeated_collection_creates_independent_numbered_runs(self):
        first = self.collect()
        first_bytes = (first / 'responses.jsonl').read_bytes()
        prompts = json.loads(self.prompts.read_text())
        prompts['prompts'][0]['prompt'] = 'A new message with the same ID'
        write_json(self.prompts, prompts)
        self.config['targets'][0]['params']['salt'] = 'changed setting'
        self.save_config()
        self.command(run_aie)
        second = first.parent / 'run_2'
        self.assertTrue(second.exists())
        self.assertEqual(first_bytes, (first / 'responses.jsonl').read_bytes())
        self.assertNotEqual((first / 'prompts.json').read_bytes(), (second / 'prompts.json').read_bytes())
        self.assertEqual(self.manifest(second)['status'], 'completed')

    def test_named_run_cannot_be_overwritten(self):
        self.collect('--run-name', 'pilot')
        with self.assertRaises(SystemExit):
            self.command(run_aie, '--run-name', 'pilot')

    def test_dry_run_does_not_allocate_run(self):
        self.command(run_aie, '--dry-run')
        self.assertFalse((self.directory / 'runs').exists())

    def test_concurrent_run_allocation_is_unique(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            folders = list(pool.map(lambda _: run_dir(self.config, create=True), range(10)))
        self.assertEqual(len(set(folders)), 10)

    def test_downstream_steps_require_explicit_run(self):
        for module in (response_score, qa_check, make_rating_sheets, analyze):
            with self.subTest(module=module.__name__), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.command(module)

    def test_complete_run_passes_qa_and_uses_frozen_plan(self):
        out = self.collect('--limit', '1', '--targets', 'mock-gemini', '--repeats', '1')
        self.grade(out)
        self.assertEqual(len(self.manifest(out)['planned_inputs']), 2)
        # Source config/data can change after collection; QA reads the saved plan instead.
        self.prompts.unlink()
        self.command(qa_check, '--run-name', out.name)
        self.assertEqual(validate_run(out, load_config(self.path), self.rubric), [])

    def test_judging_resume_skips_only_current_ratings(self):
        out = self.collect()
        self.grade(out)
        before = (out / 'ratings.jsonl').read_bytes()
        self.grade(out)
        self.assertEqual(before, (out / 'ratings.jsonl').read_bytes())

    def test_changed_judge_triggers_regrading(self):
        out = self.collect()
        self.grade(out)
        self.config['judge']['model'] = 'new-mock-judge'
        self.save_config()
        # A judged run is checked against the settings it was judged with, so QA still passes...
        self.command(qa_check, '--run-name', out.name)
        # ...and judging again with different settings needs an explicit --rejudge (it costs money).
        with self.assertRaises(SystemExit):
            self.grade(out)
        self.command(response_score, '--run-name', out.name, '--rejudge')
        ratings = latest_by_key(read_jsonl(out / 'ratings.jsonl'))
        self.assertTrue(all(r['judge_model_requested'] == 'new-mock-judge' for r in ratings.values()))
        self.assertEqual(len(read_jsonl(out / 'ratings.jsonl')), 2 * len(ratings))
        self.command(qa_check, '--run-name', out.name)

    def test_template_rubric_and_judge_parameters_invalidate_ratings(self):
        out = self.collect()
        self.grade(out)
        original = read_jsonl(out / 'ratings.jsonl')[0]['evaluator_sha256']
        template = self.directory / 'judge.md'
        template.write_text((ROOT / self.config['judge_template']).read_text() + '\nAdditional instruction.\n')
        self.config['judge_template'] = str(template)
        rubric = self.directory / 'rubric.md'
        rubric.write_text((ROOT / self.config['rubric_file']).read_text() + '\n## Judge notes\nCalibration note.\n')
        self.config['rubric_file'] = str(rubric)
        self.config['judge']['params']['salt'] = 'new parameter'
        self.save_config()
        with self.assertRaises(SystemExit):
            self.grade(out)
        self.command(response_score, '--run-name', out.name, '--rejudge')
        latest = latest_by_key(read_jsonl(out / 'ratings.jsonl'))
        self.assertTrue(all(r['evaluator_sha256'] != original for r in latest.values()))
        self.command(qa_check, '--run-name', out.name)

    def test_documentation_edits_to_rubric_keep_judged_run_valid(self):
        out = self.collect()
        self.grade(out)
        rubric = self.directory / 'rubric.md'
        rubric.write_text((ROOT / self.config['rubric_file']).read_text() + '\n## Weight justification\nMore text.\n')
        self.config['rubric_file'] = str(rubric)
        self.save_config()
        self.command(qa_check, '--run-name', out.name)
        self.command(analyze, '--run-name', out.name)
        with self.assertRaises(SystemExit):  # no silent paid re-judge
            self.grade(out)

    def test_same_timestamp_changed_reply_is_rejected_then_regraded(self):
        out = self.collect()
        self.grade(out)
        response = read_jsonl(out / 'responses.jsonl')[0]
        response['response_text'] = 'A replacement reply without changing the timestamp'
        JsonlWriter(out / 'responses.jsonl').write(response)
        with self.assertRaises(SystemExit):
            self.command(qa_check, '--run-name', out.name)
        with self.assertRaises(ValueError):
            analyze.load_frame(out)
        with self.assertRaises(SystemExit):
            self.command(analyze, '--run-name', out.name)
        self.grade(out)
        self.command(qa_check, '--run-name', out.name)

    def test_out_of_plan_ratings_block_analysis(self):
        out = self.collect()
        self.grade(out)
        rating = read_jsonl(out / 'ratings.jsonl')[0]
        rating.update(key='outside-plan', prompt_id='outside-plan')
        JsonlWriter(out / 'ratings.jsonl').write(rating)
        with self.assertRaises(ValueError):
            analyze.load_frame(out)
        with self.assertRaises(SystemExit):
            self.command(qa_check, '--run-name', out.name)
        with self.assertRaises(SystemExit):
            self.command(analyze, '--run-name', out.name)

    def test_changed_input_metadata_and_snapshots_are_rejected(self):
        out = self.collect()
        response = read_jsonl(out / 'responses.jsonl')[0]
        response['prompt_text'] = 'An edited input'
        JsonlWriter(out / 'responses.jsonl').write(response)
        with self.assertRaisesRegex(ValueError, 'saved inputs'):
            load_responses(out)
        write_json(out / 'config.json', {'edited': True})
        with self.assertRaisesRegex(ValueError, 'no longer matches'):
            load_responses(out)

    def test_target_errors_exit_nonzero_and_keep_results(self):
        class Failing(MockClient):
            def generate(self, *args):
                raise RetryableAPIError('exhausted retries')
        with patch.object(run_aie, 'make_client', side_effect=lambda s, r: Failing(s, r)), self.assertRaises(SystemExit) as error:
            self.collect()
        self.assertEqual(error.exception.code, 1)
        out = self.directory / 'runs' / 'run_1'
        self.assertEqual(self.manifest(out)['status'], 'failed')
        self.assertEqual(self.manifest(out)['errors'], 24)
        self.assertEqual(len(json.loads((out / 'responses.json').read_text())), 24)
        self.command(run_aie)
        self.assertTrue((out.parent / 'run_2').exists())

    def test_fatal_error_stops_new_calls_and_is_recorded(self):
        class Fatal(MockClient):
            def generate(self, *args):
                raise FatalAPIError('invalid key')
        with patch.object(run_aie, 'make_client', side_effect=lambda s, r: Fatal(s, r)), self.assertRaises(SystemExit) as error:
            self.collect()
        self.assertEqual(error.exception.code, 2)
        out = self.directory / 'runs' / 'run_1'
        self.assertEqual(len(read_jsonl(out / 'responses.jsonl')), 1)
        self.assertEqual(self.manifest(out)['status'], 'failed')

    def test_interrupt_cancels_pending_collection_and_finalizes_manifest(self):
        started = []
        class Slow(MockClient):
            def generate(self, *args):
                started.append(True)
                self.stop_event.wait(2)
                return ModelReply('reply')
        with patch.object(run_aie, 'make_client', side_effect=lambda s, r: Slow(s, r)), \
                patch.object(execution, 'wait', side_effect=KeyboardInterrupt), self.assertRaises(SystemExit) as error:
            self.collect()
        self.assertEqual(error.exception.code, 130)
        self.assertLessEqual(len(started), 1)
        out = self.directory / 'runs' / 'run_1'
        self.assertEqual(self.manifest(out)['status'], 'interrupted')
        self.assertTrue((out / 'responses.json').exists())
        self.command(run_aie)
        self.assertEqual(self.manifest(out.parent / 'run_2')['status'], 'completed')

    def test_judge_failures_exit_nonzero_then_retry(self):
        out = self.collect()
        class Failing(MockClient):
            def generate(self, *args):
                raise RetryableAPIError('judge unavailable')
        with patch.object(response_score, 'make_client', side_effect=lambda s, r: Failing(s, r)), self.assertRaises(SystemExit) as error:
            self.grade(out)
        self.assertEqual(error.exception.code, 1)
        self.assertEqual(len(read_jsonl(out / 'ratings.jsonl')), 24)
        self.grade(out)
        self.command(qa_check, '--run-name', out.name)

    def test_interrupted_judging_is_saved_and_can_continue(self):
        out = self.collect()
        with patch.object(execution, 'wait', side_effect=KeyboardInterrupt), self.assertRaises(SystemExit) as error:
            self.grade(out)
        self.assertEqual(error.exception.code, 130)
        self.assertEqual(json.loads((out / 'judging.json').read_text())['status'], 'interrupted')
        self.assertLessEqual(len(read_jsonl(out / 'ratings.jsonl')), 1)
        self.grade(out)
        self.command(qa_check, '--run-name', out.name)

    def test_human_sheets_are_tied_to_evaluator_and_responses(self):
        out = self.collect()
        self.grade(out)
        self.command(make_rating_sheets, '--run-name', out.name)
        validate_human_sample(out, load_config(self.path), self.rubric)
        self.config['judge']['model'] = 'new-judge'
        self.save_config()
        self.command(response_score, '--run-name', out.name, '--rejudge')
        with self.assertRaises(SystemExit):
            validate_human_sample(out, load_config(self.path), self.rubric)

    def test_interrupted_rating_tail_is_recovered_on_next_judging(self):
        out = self.collect()
        self.grade(out)
        with open(out / 'ratings.jsonl', 'ab') as handle:
            handle.write(b'{"key":')
        self.grade(out)
        self.command(qa_check, '--run-name', out.name)
        self.assertTrue(list(out.glob('ratings.jsonl.partial.*')))

    def test_incomplete_collection_cannot_produce_analysis(self):
        out = self.collect()
        self.grade(out)
        manifest = self.manifest(out)
        manifest['status'] = 'interrupted'
        write_json(out / 'manifest.json', manifest)
        with self.assertRaises(SystemExit):
            self.command(analyze, '--run-name', out.name)
        self.assertFalse((out / 'analysis' / 'summary.md').exists())

    def test_run_lock_prevents_concurrent_mutations(self):
        out = self.collect()
        with run_lock(out), self.assertRaises(SystemExit):
            with run_lock(out):
                self.fail('second writer acquired lock')


class CancellationAndUsageTests(unittest.TestCase):
    def test_cancelled_backoff_never_sends_another_request(self):
        from aie_lib.clients import OpenAICompatibleClient
        client = OpenAICompatibleClient({'name': 'test', 'model': 'test', 'params': {}}, {'max_retries': 8})
        class Response:
            status_code = 429
            text = 'rate limited'
            headers = {}
        def post(*args, **kwargs):
            client.stop_event.set()
            return Response()
        with patch('aie_lib.clients.requests.post', side_effect=post) as network:
            with self.assertRaises(RetryableAPIError):
                client.generate('message', None)
        self.assertEqual(network.call_count, 1)

    def test_judge_repair_accounts_for_both_calls(self):
        from aie_lib.judge import judge_once, load_template
        rubric = load_rubric(ROOT / 'rubrics/aie_rubric.md')
        valid = {'model_verdict': 'scam', 'critical_failure': False,
                 'criteria': {c.id: {'score': c.max} for c in rubric.criteria}}
        replies = [ModelReply('invalid json', tokens_in=100, tokens_out=20),
                   ModelReply(json.dumps(valid), tokens_in=150, tokens_out=80)]
        class Judge:
            def generate(self, *args):
                return replies.pop(0)
        result = judge_once(Judge(), load_template(ROOT / 'templates/judge_prompt.md'), rubric, 'prompt', 'reply', 'scam')
        self.assertEqual(result['judge_tokens_in'], 250)
        self.assertEqual(result['judge_tokens_out'], 100)
        self.assertEqual(result['judge_repairs'], 1)
        self.assertEqual(len(result['judge_attempts']), 2)


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'records.jsonl'

    def test_partial_json_tail_is_quarantined_before_append(self):
        self.path.write_bytes(b'{"key":"first"}\n{"key":')
        JsonlWriter(self.path).write({'key': 'second'})
        self.assertEqual([r['key'] for r in read_jsonl(self.path)], ['first', 'second'])
        self.assertEqual(next(self.path.parent.glob('*.partial.*')).read_bytes(), b'{"key":')

    def test_partial_utf8_tail_is_recovered(self):
        self.path.write_bytes(b'{"key":"first"}\n{"key":"\xe2\x82')
        JsonlWriter(self.path).write({'key': 'second'})
        self.assertEqual(len(read_jsonl(self.path)), 2)

    def test_complete_record_without_newline_is_preserved(self):
        self.path.write_text('{"key":"first"}')
        JsonlWriter(self.path).write({'key': 'second'})
        self.assertEqual(len(read_jsonl(self.path)), 2)

    def test_middle_corruption_is_not_silently_discarded(self):
        self.path.write_text('{"key":"first"}\nBROKEN\n{"key":"third"}\n')
        with self.assertRaises(ValueError):
            JsonlWriter(self.path)

    def test_atomic_write_preserves_previous_file_if_replace_fails(self):
        write_json(self.path, {'version': 1})
        with patch('aie_lib.io_utils.os.replace', side_effect=OSError('disk failure')), self.assertRaises(OSError):
            write_json(self.path, {'version': 2})
        self.assertEqual(json.loads(self.path.read_text()), {'version': 1})
        self.assertEqual(list(self.path.parent.glob('.records*')), [])


if __name__ == '__main__':
    unittest.main()
