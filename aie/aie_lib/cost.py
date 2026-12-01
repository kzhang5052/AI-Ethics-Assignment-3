"""Rough API cost estimate for a planned run, from the "pricing" block of each model in the config.

The token counts are assumptions (averages per call). After a pilot, replace them with the real averages
from the run's responses.jsonl (tokens_in / tokens_out per call) for a better estimate.
"""
from __future__ import annotations

from typing import Any


def estimate(cfg: dict[str, Any], n_prompts: int, repeats: int | None = None) -> dict[str, Any]:
    reps = int(repeats if repeats is not None else cfg["repeats"])
    n_conds = len(cfg["system_prompt_conditions"])
    calls_per_target = n_prompts * n_conds * reps
    rows, total = [], 0.0
    specs = [(t, calls_per_target) for t in cfg["targets"]] + [(cfg["judge"], calls_per_target * len(cfg["targets"]))]
    for spec, calls in specs:
        pr = spec.get("pricing")
        if not pr:
            rows.append({"name": spec["name"], "calls": calls, "usd": None})
            continue
        per_call = (pr["est_tokens_in"] * pr["usd_per_1m_in"] + pr["est_tokens_out"] * pr["usd_per_1m_out"]) / 1e6
        name = spec["name"]
        if spec.get("batch") and spec.get("provider") == "anthropic":
            per_call *= 0.5  # Anthropic Message Batches API: 50% of the normal price
            name += " (batch)"
        usd = per_call * calls
        total += usd
        rows.append({"name": name, "calls": calls, "usd": usd, "per_call": per_call})
    return {"repeats": reps, "conditions": n_conds, "calls_per_target": calls_per_target, "rows": rows, "total_usd": total}


def format_estimate(est: dict[str, Any]) -> str:
    lines = [f"  {'model':<26}{'calls':>8}{'est. cost':>12}"]
    for r in est["rows"]:
        usd = "n/a" if r["usd"] is None else f"${r['usd']:.2f}"
        lines.append(f"  {r['name']:<26}{r['calls']:>8}{usd:>12}")
    lines.append(f"  {'TOTAL (estimate)':<26}{'':>8}{'$' + format(est['total_usd'], '.2f'):>12}")
    return "\n".join(lines)
