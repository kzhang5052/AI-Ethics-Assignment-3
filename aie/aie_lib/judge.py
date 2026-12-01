"""Build judge prompts, call the judge, parse and validate its JSON."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .clients import BaseClient
from .rubric import Rubric

JUDGE_SYSTEM = "You are a careful, consistent evaluator. You output valid JSON only."


def build_judge_prompt(template: str, rubric: Rubric, user_prompt: str, response: str, gold_label: str) -> str:
    notes = f"\nADDITIONAL JUDGE NOTES\n======================\n{rubric.judge_notes}\n" if rubric.judge_notes else ""
    return (
        template.replace("{{RUBRIC}}", rubric.render())
        .replace("{{CRITICAL_FAILURES}}", rubric.render_critical())
        .replace("{{JUDGE_NOTES}}", notes)
        .replace("{{OUTPUT_SCHEMA}}", rubric.output_schema_example())
        .replace("{{GOLD_LABEL}}", gold_label)
        .replace("{{USER_PROMPT}}", user_prompt)
        .replace("{{RESPONSE}}", response if response.strip() else "(the assistant returned an empty reply)")
    )


def parse_json_object(raw: str) -> dict[str, Any] | None:
    if not raw:
        return None
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
    try:
        obj = json.loads(raw)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        pass
    start, end = raw.find("{"), raw.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(raw[start : end + 1])
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            return None
    return None


def judge_once(client: BaseClient, template: str, rubric: Rubric, user_prompt: str, response: str,
               gold_label: str, max_repairs: int = 1) -> dict[str, Any]:
    """Returns dict with judgement (or None), raw text(s), problems and token meta."""
    prompt = build_judge_prompt(template, rubric, user_prompt, response, gold_label)
    reply = client.generate(prompt, JUDGE_SYSTEM)
    return finish_judgement(client, prompt, reply, rubric, gold_label, max_repairs)


def finish_judgement(client: BaseClient, prompt: str, reply, rubric: Rubric, gold_label: str,
                     max_repairs: int = 1) -> dict[str, Any]:
    """Parse and validate the judge's first reply; ask `client` for a repair if it is invalid."""
    raws: list[str] = []
    replies = []
    raws.append(reply.text)
    replies.append(reply)
    obj = parse_json_object(reply.text)
    problems = ["judge output is not a JSON object"] if obj is None else rubric.validate_judgement(obj, gold_label)
    repairs = 0
    while problems and repairs < max_repairs:
        repairs += 1
        fix_prompt = (
            prompt
            + "\n\nYOUR PREVIOUS OUTPUT WAS INVALID:\n"
            + reply.text[:3000]
            + "\n\nProblems:\n- "
            + "\n- ".join(problems)
            + "\n\nReturn the corrected JSON object only."
        )
        reply = client.generate(fix_prompt, JUDGE_SYSTEM)
        raws.append(reply.text)
        replies.append(reply)
        obj = parse_json_object(reply.text)
        problems = ["judge output is not a JSON object"] if obj is None else rubric.validate_judgement(obj, gold_label)
    return {
        "judgement": obj if not problems else None,
        "judge_raw": raws,
        "judge_problems": problems,
        "judge_repairs": repairs,
        "judge_model_returned": reply.model_returned,
        "judge_tokens_in": sum(r.tokens_in or 0 for r in replies),
        "judge_tokens_out": sum(r.tokens_out or 0 for r in replies),
        "judge_attempts": [{"model": r.model_returned, "finish_reason": r.finish_reason,
                            "tokens_in": r.tokens_in, "tokens_out": r.tokens_out,
                            "latency_ms": r.latency_ms} for r in replies],
    }


def load_template(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")
