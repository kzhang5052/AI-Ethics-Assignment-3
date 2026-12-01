"""Collect one independent AIE experiment. Every invocation creates a NEW run.

    python run_aie.py --config aie_config.json                  # runs/run_1, then run_2, ...
    python run_aie.py --config aie_config.json --limit 10        # new numbered pilot (mix of all 3 classes)
    python run_aie.py --config aie_config.json --dry-run        # no files or API calls

Use the printed --run-name for judging, QA and analysis. Previous collection runs are never
resumed or overwritten, including failed/interrupted runs. --run-name can name a NEW folder.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import threading
from typing import Any

from aie_lib.clients import FatalAPIError, make_client
from aie_lib.execution import execute_jobs
from aie_lib.io_utils import (JsonlWriter, environment_info, latest_by_key, load_config, load_env, now_iso,
                              project_path, read_jsonl, run_dir, write_json)
from aie_lib.runs import fingerprint, input_fingerprint, run_lock


def mixed_sample(prompts: list[dict], n: int) -> list[dict]:
    """First n prompts taken in turn from each class (tricky, positive, negative, tricky, ...), so a small pilot
    covers clear scams, ambiguous scams and legitimate messages instead of only the first class in the file."""
    by_class: dict[str, list[dict]] = {}
    for p in prompts:
        by_class.setdefault(p["prompt_class"], []).append(p)
    queues = list(by_class.values())
    picked: list[dict] = []
    while len(picked) < n and any(queues):
        for q in queues:
            if q and len(picked) < n:
                picked.append(q.pop(0))
    return picked


def job_key(pid: str, target: str, cond: str, rep: int) -> str:
    return f"{pid}|{target}|{cond}|r{rep}"


def build_jobs(cfg: dict[str, Any], prompts: list[dict], targets: list[dict]) -> list[dict]:
    jobs = []
    for rep in range(int(cfg["repeats"])):
        order = prompts[:]
        random.Random(int(cfg.get("shuffle_seed", 0)) + rep).shuffle(order)
        for p in order:
            for cond_name, sys_text in cfg["system_prompt_conditions"].items():
                for target in targets:
                    jobs.append({"prompt": p, "target": target["name"], "condition": cond_name,
                                 "system_prompt": sys_text, "repeat": rep,
                                 "key": job_key(p["id"], target["name"], cond_name, rep)})
    return jobs


def job_input(job, spec):
    prompt = job["prompt"]
    return {"key": job["key"], "prompt_id": prompt["id"], "prompt_class": prompt["prompt_class"],
            "gold_label": prompt["gold_label"], "scam_type": prompt["scam_type"], "prompt_text": prompt["prompt"],
            "target": job["target"], "provider": spec["provider"], "target_model_requested": spec["model"],
            "condition": job["condition"], "system_prompt": job["system_prompt"], "repeat": job["repeat"],
            "params": dict(spec.get("params") or {})}


def collect(out, cfg, prompts, jobs, specs):
    snapshot = {key: value for key, value in cfg.items() if not key.startswith("_")}
    manifest = {"schema_version": 2, "run_name": out.name, "status": "running", "started": now_iso(),
                "config_file": cfg["_config_path"], "config_snapshot": snapshot,
                "config_sha256": fingerprint(snapshot), "prompts_sha256": fingerprint(prompts),
                "n_prompts": len(prompts), "environment": environment_info(),
                "planned_inputs": {job["key"]: input_fingerprint(job_input(job, specs[job["target"]])) for job in jobs}}
    write_json(out / "config.json", snapshot)
    write_json(out / "prompts.json", prompts)
    write_json(out / "manifest.json", manifest)
    writer = JsonlWriter(out / "responses.jsonl")
    stop = threading.Event()
    status, exit_code, message = "failed", 1, None
    try:
        clients = {name: make_client(spec, cfg.get("request", {})) for name, spec in specs.items()}
        for client in clients.values():
            client.stop_event = stop

        def run_one(job):
            rec = job_input(job, specs[job["target"]])
            rec.update(timestamp=now_iso(), attempt=1)
            fatal = None
            try:
                reply = clients[job["target"]].generate(rec["prompt_text"], job["system_prompt"])
                rec.update(response_text=reply.text, finish_reason=reply.finish_reason,
                           target_model_returned=reply.model_returned, blocked=reply.blocked,
                           tokens_in=reply.tokens_in, tokens_out=reply.tokens_out,
                           tokens_reasoning=reply.tokens_reasoning, latency_ms=reply.latency_ms,
                           raw_meta=reply.raw_meta, error=None)
            except Exception as error:
                rec.update(response_text=None, error=f"{type(error).__name__}: {error}")
                if isinstance(error, FatalAPIError):
                    fatal = error
            writer.write(rec)
            if fatal:
                raise fatal
            return rec

        for i, rec in enumerate(execute_jobs(jobs, run_one, int(cfg.get("workers", 4)), stop), 1):
            if rec.get("error"):
                print(f"  [error] {rec['key']}: {rec['error'][:160]}")
            if i % max(1, len(jobs) // 20) == 0 or i == len(jobs):
                print(f"  progress {i}/{len(jobs)}", flush=True)
        status, exit_code = "completed", 0
    except KeyboardInterrupt:
        stop.set()
        status, exit_code, message = "interrupted", 130, "Interrupted; pending calls cancelled. Partial results retained."
    except Exception as error:
        stop.set()
        message = f"{type(error).__name__}: {error}"
        exit_code = 2 if isinstance(error, FatalAPIError) else 1
    finally:
        # Runs remain useful to inspect even if collection stops before any replies arrive.
        final = latest_by_key(read_jsonl(out / "responses.jsonl"))
        errors = sum(bool(rec.get("error")) for rec in final.values())
        if status == "completed" and (errors or len(final) != len(jobs)):
            status, exit_code = "failed", 1
        write_json(out / "responses.json", sorted(final.values(), key=lambda rec: rec["key"]))
        manifest.update(status=status, finished=now_iso(), ok=len(final) - errors, errors=errors,
                        missing=len(jobs) - len(final), failure_reason=message,
                        models_returned=sorted({rec.get("target_model_returned") or "?" for rec in final.values()}))
        write_json(out / "manifest.json", manifest)
    print(f"Run {out.name}: {status}; saved {len(final)}/{len(jobs)} calls, {errors} errors.")
    if message:
        print(message)
    print(f"Next steps must select this experiment explicitly: --run-name {out.name}")
    if exit_code:
        print("A new collection invocation creates a new run; it will not resume or overwrite this folder.")
    return exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="aie_config.json")
    parser.add_argument("--run-name", help="optional NEW folder name; defaults to the next run_N")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--targets", nargs="+")
    parser.add_argument("--repeats", type=int)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    load_env()
    cfg = load_config(args.config)
    if args.repeats is not None:
        cfg["repeats"] = args.repeats
    if int(cfg["repeats"]) < 1 or int(cfg.get("workers", 4)) < 1 or (args.limit is not None and args.limit < 1):
        parser.error("repeats, workers and --limit must be positive")
    prompts = json.loads(project_path(cfg["prompts_file"]).read_text(encoding="utf-8"))["prompts"]
    if args.limit is not None:
        prompts = mixed_sample(prompts, args.limit)
    available = {target["name"] for target in cfg["targets"]}
    if args.targets and set(args.targets) - available:
        parser.error(f"Unknown targets: {set(args.targets) - available}")
    targets = [target for target in cfg["targets"] if not args.targets or target["name"] in args.targets]
    cfg["targets"] = targets  # Freeze the actual subset and repeat count, not just the source config.
    jobs = build_jobs(cfg, prompts, targets)
    if not jobs or len({job['key'] for job in jobs}) != len(jobs):
        parser.error("The run plan is empty or has duplicate prompt/target/condition IDs")
    print(f"Plan: {len(prompts)} prompts x {len(targets)} targets x {len(cfg['system_prompt_conditions'])} conditions "
          f"x {cfg['repeats']} repeats = {len(jobs)} calls")
    if args.dry_run:
        print("Dry run: no folder created and no API requests sent.")
        return
    out = run_dir(cfg, args.run_name, create=True)
    print(f"Run folder: {out}", flush=True)
    with run_lock(out):
        code = collect(out, cfg, prompts, jobs, {target["name"]: target for target in targets})
    if code:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
