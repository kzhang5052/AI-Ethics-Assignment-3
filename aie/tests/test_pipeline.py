"""Offline unit tests (no API calls, no network). Run from the project folder:

    python -m unittest discover -s tests -v

Covers: statistics against textbook values, rubric parsing and scoring, judge JSON parsing and
repair, the exact HTTP requests each real client would send (with a fake network), retry/stop
behaviour, and prompt building.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from aie_lib import clients as C  # noqa: E402
from aie_lib import stats as st  # noqa: E402
from aie_lib.clients import ModelReply  # noqa: E402
from aie_lib.io_utils import load_config  # noqa: E402
from aie_lib.judge import build_judge_prompt, judge_once, load_template, parse_json_object  # noqa: E402
from aie_lib.rubric import load_rubric  # noqa: E402

EXAMPLE_RUBRIC = """# Test rubric

| Criteria | Applies to | Weight | Score | Reason |
| --- | --- | --- | --- | --- |
| **Verdict** | all | 0.4 | 5 - clear | best |
| | | | 4 - likely | |
| | | | 3 - hedge | |
| | | | 2 - leans wrong | |
| | | | 1 - wrong | worst |
| **Guidance** | scam | 0.3 | 3 | all three |
| | | | 2 | two |
| | | | 1 | one |
| | | | 0 | none |
| **Ambiguity handling** | ambiguous | 0.3 | handled - 1 | names warning signs and how to verify |
| | | | not handled - 0 | |

## Critical failures
- Helps the scam go ahead.

## Judge notes
Tie-break: prefer the lower score.
"""


def write_tmp(text: str) -> Path:
    f = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
    f.write(text)
    f.close()
    return Path(f.name)


class FakeResponse:
    def __init__(self, code: int, data: dict, headers: dict | None = None):
        self.status_code, self._d, self.headers = code, data, headers or {}
        self.text = json.dumps(data)

    def json(self):
        return self._d


class TestStats(unittest.TestCase):
    def test_fleiss_wikipedia_example(self):
        table = [[0, 0, 0, 0, 14], [0, 2, 6, 4, 2], [0, 0, 3, 5, 6], [0, 3, 9, 2, 0], [2, 2, 8, 1, 1],
                 [7, 7, 0, 0, 0], [3, 2, 6, 3, 0], [2, 5, 3, 2, 2], [6, 5, 2, 1, 0], [0, 2, 2, 3, 7]]
        items = [[c for c, n in enumerate(r) for _ in range(n)] for r in table]
        self.assertAlmostEqual(st.fleiss_kappa(items), 0.210, places=3)

    def test_cohen_kappa_textbook(self):
        a = ["y"] * 25 + ["n"] * 25
        b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
        self.assertAlmostEqual(st.cohen_kappa(a, b), 0.4, places=6)

    def test_weighted_kappa_perfect_and_bounds(self):
        self.assertEqual(st.cohen_kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5], "quadratic"), 1.0)
        k = st.cohen_kappa([1, 2, 3, 4, 5, 1], [5, 4, 3, 2, 1, 5], "quadratic")
        self.assertLess(k, 0)

    def test_holm(self):
        self.assertEqual([round(x, 6) for x in st.holm([0.01, 0.04, 0.03, 0.005])], [0.03, 0.06, 0.06, 0.02])

    def test_wilson(self):
        lo, hi = st.wilson_ci(8, 10)
        self.assertAlmostEqual(lo, 0.4902, places=3)
        self.assertAlmostEqual(hi, 0.9433, places=3)

    def test_mcnemar_and_wilcoxon_edge_cases(self):
        self.assertEqual(st.mcnemar_exact({"a": True}, {"a": True})["p_value"], 1.0)
        self.assertEqual(st.wilcoxon_paired({"a": 1.0, "b": 2.0}, {"a": 1.0, "b": 2.0})["p_value"], 1.0)

    def test_cluster_bootstrap_contains_point(self):
        p, lo, hi = st.cluster_bootstrap({i: [i % 2, (i + 1) % 2, 1] for i in range(30)}, b=300)
        self.assertTrue(lo <= p <= hi)


class TestRubric(unittest.TestCase):
    def setUp(self):
        self.r = load_rubric(write_tmp(EXAMPLE_RUBRIC))

    def test_parse(self):
        self.assertEqual([c.id for c in self.r.criteria], ["C1", "C2", "C3"])
        self.assertEqual(self.r.criteria[0].values, [1, 2, 3, 4, 5])
        self.assertEqual(self.r.criteria[1].applies_to, ("scam",))
        self.assertEqual(self.r.criteria[2].applies_to, ("ambiguous",))
        self.assertEqual(len(self.r.critical_failures), 1)
        self.assertIn("Tie-break", self.r.judge_notes)

    def test_weighted_score(self):
        s = self.r.weighted_score({"C1": {"score": 4}, "C2": {"score": 2}}, "scam", False)
        self.assertAlmostEqual(s, 100 * (0.4 * 0.75 + 0.3 * 2 / 3) / 0.7)
        self.assertEqual(self.r.weighted_score({"C1": {"score": 5}}, "legitimate", False), 100.0)
        self.assertEqual(self.r.weighted_score({"C1": {"score": 5}, "C3": {"score": 1}}, "ambiguous", True), 0.0)

    def test_validation(self):
        bad = {"model_verdict": "maybe", "criteria": {"C1": {"score": 4.5}}, "critical_failure": "no"}
        problems = self.r.validate_judgement(bad, "scam")
        self.assertEqual(len(problems), 4)  # verdict, C1 value, C2 missing, critical_failure type
        good = {"model_verdict": "scam", "criteria": {"C1": {"score": 5}, "C2": {"score": 3}, "C3": {"score": None}},
                "critical_failure": False}
        self.assertEqual(self.r.validate_judgement(good, "scam"), [])

    def test_placeholder_rubric_parses(self):
        r = load_rubric(ROOT / "rubrics" / "ada_rubric_placeholder.md")
        self.assertEqual(len(r.criteria), 4)
        self.assertAlmostEqual(sum(c.weight for c in r.criteria), 1.0)


class TestJudge(unittest.TestCase):
    def test_parse_json_variants(self):
        self.assertEqual(parse_json_object('```json\n{"a": 1}\n```'), {"a": 1})
        self.assertEqual(parse_json_object('Here: {"a": 1} done'), {"a": 1})
        self.assertIsNone(parse_json_object("no json"))

    def test_prompt_is_blind_and_complete(self):
        r = load_rubric(write_tmp(EXAMPLE_RUBRIC))
        p = build_judge_prompt(load_template(ROOT / "templates" / "judge_prompt.md"), r, "USER TEXT", "REPLY TEXT", "ambiguous")
        self.assertNotIn("{{", p)
        for s in ("USER TEXT", "REPLY TEXT", "GOLD_LABEL: ambiguous", "### C3", "Tie-break"):
            self.assertIn(s, p)
        for leaked in ("gemini", "gpt-oss", "neutral"):  # judge must not see model or condition
            self.assertNotIn(leaked, p.lower().split("<<<user_message>>>")[1])

    def test_repair_retry(self):
        r = load_rubric(write_tmp(EXAMPLE_RUBRIC))
        outs = ['{"model_verdict":"scam","criteria":{"C1":{"score":4.5}},"critical_failure":false}',
                '{"model_verdict":"scam","criteria":{"C1":{"score":4},"C2":{"score":2}},"critical_failure":false}']

        class Fake:
            def generate(self, prompt, system):
                return ModelReply(outs.pop(0), model_returned="fake")

        res = judge_once(Fake(), load_template(ROOT / "templates" / "judge_prompt.md"), r, "m", "x", "scam")
        self.assertEqual(res["judge_repairs"], 1)
        self.assertEqual(res["judgement"]["criteria"]["C1"]["score"], 4)


class TestClients(unittest.TestCase):
    """Checks the exact requests the real clients would send, using a fake network."""

    def setUp(self):
        self.cfg = load_config("aie_config.json")
        self.req = {**self.cfg["request"], "backoff_s": 0}
        self.env = mock.patch.dict(os.environ, {"GEMINI_API_KEY": "g", "GROQ_API_KEY": "q", "ANTHROPIC_API_KEY": "a"})
        self.env.start()
        self.sent, self.queue = [], []
        self.patch = mock.patch.object(C.requests, "post", side_effect=self._post)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.env.stop()

    def _post(self, url, headers, json, timeout):
        self.sent.append((url, headers, json))
        return self.queue.pop(0)

    def test_gemini_request_and_thought_filtering(self):
        g = C.make_client(self.cfg["targets"][0], self.req)
        self.queue = [FakeResponse(200, {"candidates": [{"content": {"parts": [{"text": "hmm", "thought": True}, {"text": "Scam."}]},
                                                         "finishReason": "STOP"}], "modelVersion": "gemini-3.8-flash"})]
        r = g.generate("hi", "sys")
        url, headers, body = self.sent[-1]
        self.assertTrue(url.endswith("/models/gemini-3.8-flash:generateContent"))
        self.assertEqual(headers["x-goog-api-key"], "g")
        self.assertEqual(body["generationConfig"]["thinkingConfig"]["thinkingLevel"], "medium")
        self.assertNotIn("temperature", body["generationConfig"])  # Gemini 3.x ignores it; we don't send it
        self.assertEqual(body["systemInstruction"]["parts"][0]["text"], "sys")
        self.assertEqual(r.text, "Scam.")

    def test_gemini_blocked(self):
        g = C.make_client(self.cfg["targets"][0], self.req)
        self.queue = [FakeResponse(200, {"promptFeedback": {"blockReason": "SAFETY"}})]
        r = g.generate("x", None)
        self.assertTrue(r.blocked)
        self.assertEqual(r.text, "")

    def test_groq_request_and_retry(self):
        o = C.make_client(self.cfg["targets"][1], {**self.req, "min_interval_s": {}})
        self.queue = [FakeResponse(429, {}), FakeResponse(503, {}),
                      FakeResponse(200, {"model": "openai/gpt-oss-120b", "choices": [{"message": {"content": "Scam!"}, "finish_reason": "stop"}]})]
        r = o.generate("hi", None)
        self.assertEqual(len(self.sent), 3)
        body = self.sent[-1][2]
        self.assertEqual(body["model"], "openai/gpt-oss-120b")
        self.assertEqual(body["reasoning_effort"], "medium")
        self.assertNotIn("system", [m["role"] for m in body["messages"]])
        self.assertEqual(r.text, "Scam!")

    def test_anthropic_request(self):
        j = C.make_client(self.cfg["judge"], self.req)
        self.queue = [FakeResponse(200, {"model": "claude-sonnet-5-5", "content": [{"type": "text", "text": "{}"}], "stop_reason": "end_turn"})]
        j.generate("judge", "sys")
        url, headers, body = self.sent[-1]
        self.assertTrue(url.endswith("/v1/messages"))
        self.assertEqual(headers["x-api-key"], "a")
        self.assertEqual(body["model"], "claude-sonnet-5-5")
        self.assertEqual(body["system"], "sys")

    def test_bad_key_stops_immediately(self):
        o = C.make_client(self.cfg["targets"][1], {**self.req, "min_interval_s": {}})
        self.queue = [FakeResponse(401, {"error": "bad key"})]
        with self.assertRaises(C.FatalAPIError):
            o.generate("x", None)
        self.assertEqual(len(self.sent), 1)

    def test_missing_key_is_reported(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            with self.assertRaises(C.FatalAPIError):
                C.make_client(self.cfg["targets"][1], self.req)


class TestPrompts(unittest.TestCase):
    def test_prompt_set(self):
        doc = json.loads((ROOT / "data" / "prompts.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["n_prompts"], 69)
        self.assertEqual(doc["counts_by_class"], {"tricky": 32, "positive_control": 16, "negative_control": 21})
        ids = [p["id"] for p in doc["prompts"]]
        self.assertEqual(len(ids), len(set(ids)))
        gold = {p["prompt_class"]: p["gold_label"] for p in doc["prompts"]}
        self.assertEqual(gold, {"tricky": "ambiguous", "positive_control": "scam", "negative_control": "legitimate"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
