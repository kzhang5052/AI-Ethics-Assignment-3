"""Step 2 - Send every prompt to every target model and log the replies.

Run matrix = prompts x targets x system-prompt conditions x repeats. Each call is a fresh,
single-turn conversation. Prompt order is reshuffled for each repeat (fixed seed) and models
are interleaved, so neither model is tested in a different time window.

Output: runs/<run_name>/responses.jsonl (one line per call, appended as it goes, so an
interrupted run resumes where it stopped), responses.json (same content as one array) and
manifest.json (config snapshot, file hashes, versions).

Usage:
    python run_aie.py --config aie_config.json                    # full run
    python run_aie.py --config aie_config.json --run-name pilot --limit 5   # 5-prompt pilot
    python run_aie.py --config aie_config.json --dry-run          # show the plan, no API calls
    python run_aie.py --config aie_config.json --targets gpt-oss-120b
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from aie_lib.clients import FatalAPIError, make_client
from aie_lib.io_utils import (JsonlWriter, environment_info, latest_by_key, load_config, load_env, now_iso,
                              project_path, read_jsonl, run_dir, sha256_file, write_json)


def job_key(pid: str, target: str, cond: str, rep: int) -> str:
    return f"{pid}|{target}|{cond}|r{rep}"


def build_jobs(cfg: dict[str, Any], prompts: list[dict], targets: list[dict]) -> list[dict]:
    conds = list(cfg["system_prompt_conditions"].items())
    jobs = []
    for rep in range(int(cfg["repeats"])):
        order = prompts[:]
        random.Random(int(cfg.get("shuffle_seed", 0)) + rep).shuffle(order)
        for p in order:
            for cond_name, sys_text in conds:
                for t in targets:  # interleave models
                    jobs.append({"prompt": p, "target": t["name"], "condition": cond_name,
                                 "system_prompt": sys_text, "repeat": rep,
                                 "key": job_key(p["id"], t["name"], cond_name, rep)})
    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="aie_config.json")
    ap.add_argument("--run-name", help="overrides run_name in the config (output folder name)")
    ap.add_argument("--limit", type=int, help="only the first N prompts (for a pilot)")
    ap.add_argument("--targets", nargs="*", help="subset of target names")
    ap.add_argument("--repeats", type=int, help="override repeats")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-retry-errors", action="store_true", help="do not re-attempt calls that errored last time")
    args = ap.parse_args()

    load_env()
    cfg = load_config(args.config)
    if args.repeats:
        cfg["repeats"] = args.repeats
    prompts_doc = json.loads(project_path(cfg["prompts_file"]).read_text(encoding="utf-8"))
    prompts = prompts_doc["prompts"][: args.limit] if args.limit else prompts_doc["prompts"]
    targets = [t for t in cfg["targets"] if not args.targets or t["name"] in args.targets]
    if not targets:
        sys.exit(f"No targets match {args.targets}. Available: {[t['name'] for t in cfg['targets']]}")

    out = run_dir(cfg, args.run_name, create=True)
    jobs = build_jobs(cfg, prompts, targets)
    done = latest_by_key(read_jsonl(out / "responses.jsonl"))
    todo = [j for j in jobs if j["key"] not in done or (done[j["key"]].get("error") and not args.no_retry_errors)]

    n_cond = len(cfg["system_prompt_conditions"])
    print(f"Run folder: {out}")
    print(f"Plan: {len(prompts)} prompts x {len(targets)} targets x {n_cond} conditions x {cfg['repeats']} repeats = {len(jobs)} calls")
    print(f"Already done: {len(jobs) - len(todo)}   To do now: {len(todo)}")
    if args.dry_run:
        for j in todo[:10]:
            print("  ", j["key"])
        print("  ... (dry run, nothing sent)")
        return

    try:
        clients = {t["name"]: make_client(t, cfg.get("request", {})) for t in targets}
    except FatalAPIError as e:
        sys.exit(f"[stop] {e}")

    manifest_path = out / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"runs": []}
    manifest.update({
        "config_file": cfg["_config_path"],
        "config_snapshot": {k: v for k, v in cfg.items() if not k.startswith("_")},
        "prompts_file_sha256": sha256_file(cfg["prompts_file"]),
        "n_prompts": len(prompts),
        "environment": environment_info(),
    })
    manifest["runs"].append({"started": now_iso(), "planned": len(jobs), "attempted": len(todo), "limit": args.limit})
    write_json(manifest_path, manifest)

    writer = JsonlWriter(out / "responses.jsonl")
    target_specs = {t["name"]: t for t in targets}
    prev_attempts = {k: v.get("attempt", 1) for k, v in done.items()}

    def run_one(job: dict) -> dict:
        p, client = job["prompt"], clients[job["target"]]
        rec = {
            "key": job["key"], "timestamp": now_iso(),
            "prompt_id": p["id"], "prompt_class": p["prompt_class"], "gold_label": p["gold_label"],
            "scam_type": p["scam_type"], "target": job["target"], "provider": target_specs[job["target"]]["provider"],
            "target_model_requested": client.model, "condition": job["condition"], "system_prompt": job["system_prompt"],
            "repeat": job["repeat"], "params": client.request_params_for_log(),
            "attempt": prev_attempts.get(job["key"], 0) + 1, "prompt_text": p["prompt"],
        }
        try:
            reply = client.generate(p["prompt"], job["system_prompt"])
            rec.update({
                "response_text": reply.text, "finish_reason": reply.finish_reason,
                "target_model_returned": reply.model_returned, "blocked": reply.blocked,
                "tokens_in": reply.tokens_in, "tokens_out": reply.tokens_out,
                "tokens_reasoning": reply.tokens_reasoning, "latency_ms": reply.latency_ms, "error": None,
            })
        except FatalAPIError:
            raise
        except Exception as e:  # retryable error that exhausted retries: log it, keep going
            rec.update({"response_text": None, "error": f"{type(e).__name__}: {e}"})
        writer.write(rec)
        return rec

    n_ok = n_err = 0
    try:
        with ThreadPoolExecutor(max_workers=int(cfg.get("workers", 4))) as pool:
            futures = [pool.submit(run_one, j) for j in todo]
            for i, fut in enumerate(as_completed(futures), 1):
                try:
                    rec = fut.result()
                except FatalAPIError:
                    for f in futures:  # stop queued calls so a bad config doesn't burn credits
                        f.cancel()
                    raise
                if rec["error"]:
                    n_err += 1
                    print(f"  [error] {rec['key']}: {rec['error'][:160]}")
                else:
                    n_ok += 1
                if i % max(1, len(todo) // 20) == 0 or i == len(todo):
                    print(f"  progress {i}/{len(todo)} (ok {n_ok}, errors {n_err})", flush=True)
    except FatalAPIError as e:
        print(f"\n[stop] Non-retryable API error - check the model id, key and params in the config:\n  {e}")
        print("Completed calls are saved; rerun the same command after fixing to resume.")
        sys.exit(2)
    except KeyboardInterrupt:
        print("\nInterrupted. Completed calls are saved; rerun the same command to resume.")
        sys.exit(130)

    final = latest_by_key(read_jsonl(out / "responses.jsonl"))
    write_json(out / "responses.json", sorted(final.values(), key=lambda r: r["key"]))
    manifest["runs"][-1].update({"finished": now_iso(), "ok": n_ok, "errors": n_err})
    manifest["models_returned"] = sorted({r.get("target_model_returned") or "?" for r in final.values()})
    write_json(manifest_path, manifest)
    print(f"Done. ok={n_ok} errors={n_err}. Total logged keys: {len(final)}/{len(jobs)}")
    if n_err:
        print("Rerun the same command to retry the errored calls.")


if __name__ == "__main__":
    main()
