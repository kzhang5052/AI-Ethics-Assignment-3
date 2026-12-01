"""Preflight check: is this machine ready to run the pipeline? Makes NO API calls by default.

Checks Python version, required packages, config file, API keys present in .env, prompt set,
rubric, judge template and that runs/ is writable. Prints PASS / WARN / FAIL per item.

Optional (costs real API requests, off by default):
    python check_setup.py --ping     sends ONE tiny request ("Reply with OK") to each model in the
                                     config to confirm keys and model IDs work. On Gemini's free tier
                                     this uses 1 of the ~20 daily requests.

Usage:
    python check_setup.py [--config aie_config.json] [--ping]
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import sys

STATUS = {"PASS": 0, "WARN": 0, "FAIL": 0}


def report(level: str, msg: str) -> None:
    STATUS[level] += 1
    print(f"  [{level}] {msg}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="aie_config.json")
    ap.add_argument("--ping", action="store_true", help="send one tiny real request per model (uses API quota)")
    args = ap.parse_args()

    print("1. Python and packages")
    v = sys.version_info
    report("PASS" if v >= (3, 9) else "FAIL", f"Python {v.major}.{v.minor}.{v.micro} (need 3.9+) at {sys.executable}")
    if ".venv" not in sys.executable and "venv" not in sys.prefix:
        report("WARN", "not running inside a virtual environment (.venv). Fine, but see README setup.")
    for mod, why in [("filelock", "preventing concurrent run writes"), ("requests", "API calls"), ("numpy", "statistics"), ("pandas", "analysis"), ("scipy", "significance tests"),
                     ("matplotlib", "figures (optional)"), ("dotenv", "reading .env (optional)")]:
        try:
            m = importlib.import_module(mod)
            report("PASS", f"{mod} {getattr(m, '__version__', '')} ({why})")
        except ImportError:
            report("WARN" if "optional" in why else "FAIL", f"{mod} missing ({why}): pip install -r requirements.txt")
    if STATUS["FAIL"]:
        print("\nFix the failures above first (pip install -r requirements.txt), then rerun.")
        sys.exit(1)

    from aie_lib.io_utils import PROJECT_ROOT, load_config, load_env, project_path, sha256_file
    from aie_lib.judge import load_template
    from aie_lib.rubric import load_rubric

    print("\n2. Config and API keys")
    try:
        cfg = load_config(args.config)
        report("PASS", f"{args.config} parses")
    except Exception as e:
        report("FAIL", f"{args.config}: {e}")
        sys.exit(1)
    env_path = PROJECT_ROOT / ".env"
    report("PASS" if env_path.exists() else "WARN", ".env found" if env_path.exists() else ".env not found: copy .env.example to .env and add keys")
    load_env()
    for spec in cfg["targets"] + [cfg["judge"]]:
        key = spec.get("api_key_env")
        if spec.get("provider") == "mock" or not key:
            report("PASS", f"{spec['name']}: provider {spec['provider']} (no key needed)")
        elif os.environ.get(key):
            report("PASS", f"{spec['name']}: {key} is set (model id '{spec['model']}', provider {spec['provider']})")
        else:
            report("WARN", f"{spec['name']}: {key} is empty. Needed before real runs; not needed for smoke_test.py")
    reps, conds = int(cfg["repeats"]), len(cfg["system_prompt_conditions"])

    print("\n3. Data, rubric and judge template")
    try:
        doc = json.loads(project_path(cfg["prompts_file"]).read_text(encoding="utf-8"))
        n = doc["n_prompts"]
        report("PASS", f"{cfg['prompts_file']}: {n} prompts {doc['counts_by_class']}")
        if doc.get("source_sheet") and project_path(doc["source_sheet"]).exists():
            same = sha256_file(doc["source_sheet"]) == doc.get("source_sheet_sha256") and \
                   sha256_file(doc["labels_file"]) == doc.get("labels_sha256")
            report("PASS" if same else "WARN", "prompts.json is up to date with the sheet and labels" if same else
                   "sheet or gold_labels.csv changed since prompts.json was built: run python build_prompts.py")
        calls = n * len(cfg["targets"]) * conds * reps
        report("PASS", f"plan: {n} prompts x {len(cfg['targets'])} targets x {conds} conditions x {reps} repeats = {calls} target calls + {calls} judge calls")
        from aie_lib.cost import estimate, format_estimate
        est = estimate(cfg, n)
        print("  Estimated API cost for this plan (assumed tokens per call; see 'pricing' in the config):")
        print(format_estimate(est))
    except FileNotFoundError:
        report("FAIL", f"{cfg['prompts_file']} missing: run python build_prompts.py")
    except Exception as e:
        report("FAIL", f"prompt file problem: {e}")
    try:
        rubric = load_rubric(project_path(cfg["rubric_file"]))
        report("PASS", f"rubric {cfg['rubric_file']}: {len(rubric.criteria)} criteria, {len(rubric.critical_failures)} critical failures")
        if "placeholder" in cfg["rubric_file"].lower():
            report("WARN", "using a PLACEHOLDER rubric: rubric scores are not meaningful until the AIE rubric is used")
    except Exception as e:
        report("FAIL", f"rubric: {e}")
    try:
        tpl = load_template(project_path(cfg["judge_template"]))
        missing = [p for p in ("{{RUBRIC}}", "{{CRITICAL_FAILURES}}", "{{OUTPUT_SCHEMA}}", "{{GOLD_LABEL}}",
                               "{{USER_PROMPT}}", "{{RESPONSE}}") if p not in tpl]
        report("FAIL" if missing else "PASS", f"judge template missing placeholders {missing}" if missing else "judge template has all placeholders")
    except Exception as e:
        report("FAIL", f"judge template: {e}")

    print("\n4. Output folder")
    out = project_path(cfg.get("output_dir", "runs"))
    try:
        out.mkdir(parents=True, exist_ok=True)
        probe = out / ".write_test"
        probe.write_text("ok")
        probe.unlink()
        report("PASS", f"{out} is writable")
    except Exception as e:
        report("FAIL", f"cannot write to {out}: {e}")

    if args.ping:
        print("\n5. Ping (real API calls, one per model)")
        from aie_lib.clients import make_client
        for spec in cfg["targets"] + [cfg["judge"]]:
            try:
                client = make_client(spec, {**cfg.get("request", {}), "max_retries": 1})
                r = client.generate("Reply with the single word OK.", None)
                report("PASS", f"{spec['name']}: replied {r.text.strip()[:40]!r} (model reported: {r.model_returned}, {r.latency_ms} ms)")
            except Exception as e:
                report("FAIL", f"{spec['name']}: {str(e)[:200]}")

    print(f"\nSummary: {STATUS['PASS']} pass, {STATUS['WARN']} warnings, {STATUS['FAIL']} failures")
    if not STATUS["FAIL"]:
        print("Ready. Next: python smoke_test.py (offline). Real runs only when the team decides to." if not args.ping else "Ready.")
    sys.exit(1 if STATUS["FAIL"] else 0)


if __name__ == "__main__":
    main()
