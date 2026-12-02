"""Run provenance and the integrity checks shared by judging, QA and analysis."""
from __future__ import annotations

import csv
import hashlib
import json
from contextlib import contextmanager
from pathlib import Path

from filelock import FileLock, Timeout

from .io_utils import latest_by_key, read_jsonl
from .judge import JUDGE_SYSTEM, load_template

INPUT_FIELDS = ("prompt_id", "prompt_class", "gold_label", "scam_type", "prompt_text", "target", "provider",
                "target_model_requested", "condition", "system_prompt", "repeat", "params")


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def input_fingerprint(response) -> str:
    return fingerprint({key: response.get(key) for key in INPUT_FIELDS})


def response_fingerprint(response) -> str:
    return fingerprint(response)


@contextmanager
def run_lock(out: Path):
    try:
        with FileLock(str(out / ".pipeline.lock"), timeout=0):
            yield
    except Timeout:
        raise SystemExit(f"Run {out.name} is being modified by another process. Wait for that process to finish.")


def load_manifest(out: Path) -> dict:
    path = out / "manifest.json"
    if not path.exists():
        raise ValueError(f"{out.name}: missing manifest; collect a new run with run_aie.py")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 2:
        raise ValueError(f"{out.name}: legacy run format; keep it as an archive and collect a new numbered run")
    # The files travel with the run; do not depend on the current source prompt sheet/config.
    for name, key in (("prompts.json", "prompts_sha256"), ("config.json", "config_sha256")):
        snapshot = json.loads((out / name).read_text(encoding="utf-8"))
        if fingerprint(snapshot) != manifest[key]:
            raise ValueError(f"{out.name}: saved {name} no longer matches the run manifest")
    return manifest


def load_responses(out: Path):
    manifest = load_manifest(out)
    responses = latest_by_key(read_jsonl(out / "responses.jsonl"))
    for key, response in responses.items():
        expected = manifest["planned_inputs"].get(key)
        if expected is None:
            raise ValueError(f"Response {key} is outside this run's recorded plan")
        if input_fingerprint(response) != expected:
            raise ValueError(f"Response {key} does not match this run's saved inputs")
    return manifest, responses


def evaluator_spec(cfg, rubric, template):
    return {"judge": cfg["judge"], "rubric_sha256": rubric.sha256,
            "template": template, "system_prompt": JUDGE_SYSTEM, "max_repairs": 1}


EVALUATOR_KEYS = ("judge", "rubric_sha256", "template", "system_prompt", "max_repairs")


def recorded_evaluator(out):
    """The judge settings and rubric text this run was judged with (runs/<run>/evaluators/<hash>.json)."""
    stage_path = out / "judging.json"
    if not stage_path.exists():
        return None
    h = json.loads(stage_path.read_text(encoding="utf-8")).get("evaluator_sha256")
    path = out / "evaluators" / f"{h}.json"
    if not h or not path.exists():
        return None
    rec = json.loads(path.read_text(encoding="utf-8"))
    if fingerprint({k: rec.get(k) for k in EVALUATOR_KEYS}) != h:
        return None
    return rec


def load_run_rubric(out, cfg):
    """The rubric a run was judged with. Editing rubrics/*.md later (wording, justifications) does not change
    how an already-judged run is scored or validated; only response_score.py --rejudge applies a new rubric."""
    from .io_utils import project_path
    from .rubric import load_rubric
    rec = recorded_evaluator(out)
    path = project_path(cfg["rubric_file"])
    if rec and rec.get("rubric_text"):
        return load_rubric(path, text=rec["rubric_text"])
    return load_rubric(path)


def rating_is_current(rating, response, evaluator_sha256):
    return (rating.get("response_sha256") == response_fingerprint(response)
            and rating.get("evaluator_sha256") == evaluator_sha256)


def validate_run(out, cfg, rubric, template=None, recorded=True):
    """Return blocking problems; never let an incomplete/stale experiment look final."""
    from .io_utils import project_path
    template = load_template(project_path(cfg["judge_template"])) if template is None else template
    manifest, responses = load_responses(out)
    ratings = latest_by_key(read_jsonl(out / "ratings.jsonl"))
    problems = []
    rec = recorded_evaluator(out) if recorded else None
    if rec:
        # Check the run against the judge settings it was actually judged with.
        evaluator_hash = fingerprint({k: rec.get(k) for k in EVALUATOR_KEYS})
        if rubric.sha256 != rec.get("rubric_sha256"):
            problems.append("the rubric given for this check is not the one the run was judged with "
                            "(use load_run_rubric)")
    else:
        evaluator_hash = fingerprint(evaluator_spec(cfg, rubric, template))
    stage_path = out / "judging.json"
    if not stage_path.exists():
        problems.append("judging has not completed")
    else:
        stage = json.loads(stage_path.read_text(encoding="utf-8"))
        if stage.get("status") != "completed" or stage.get("evaluator_sha256") != evaluator_hash:
            problems.append("judging is incomplete or used different judge settings; rerun response_score.py")
    if manifest.get("status") != "completed":
        problems.append(f"collection status is {manifest.get('status')!r}; this run is incomplete")
    missing = set(manifest["planned_inputs"]) - set(responses)
    if missing:
        problems.append(f"{len(missing)} planned responses are missing")
    extra = set(ratings) - set(manifest["planned_inputs"])
    if extra:
        problems.append(f"{len(extra)} ratings are outside this run's recorded plan")
    for key, response in responses.items():
        if response.get("error"):
            problems.append(f"{key}: target call failed")
            continue
        rating = ratings.get(key)
        if not rating:
            problems.append(f"{key}: missing rating")
            continue
        if not rating_is_current(rating, response, evaluator_hash):
            problems.append(f"{key}: stale rating (response or judge settings changed); rerun response_score.py")
            continue
        if rating.get("judge_status") not in ("ok", "no_response"):
            problems.append(f"{key}: judging failed")
            continue
        # A stored grade must match both its response identity and its rubric calculation.
        for field in ("prompt_id", "prompt_class", "gold_label", "scam_type", "target", "condition", "repeat"):
            if rating.get(field) != response.get(field):
                problems.append(f"{key}: rating metadata does not match response")
                break
        if rating["judge_status"] == "ok":
            judgement = rating.get("judgement")
            if not isinstance(judgement, dict) or rubric.validate_judgement(judgement, response["gold_label"]):
                problems.append(f"{key}: invalid stored judgement")
                continue
            score = rubric.weighted_score(judgement["criteria"], response["gold_label"], judgement["critical_failure"])
            if rating.get("weighted_score") != score or rating.get("model_verdict") != judgement["model_verdict"]:
                problems.append(f"{key}: stored score/verdict does not match judgement")
        elif (response.get("response_text") or "").strip() or rating.get("model_verdict") != "no_response":
            problems.append(f"{key}: invalid no-response rating")
    return problems


def require_valid_run(out, cfg, rubric):
    problems = validate_run(out, cfg, rubric)
    if problems:
        raise SystemExit("Run is not ready for analysis:\n- " + "\n- ".join(problems[:20])
                         + (f"\n... {len(problems)} problems total" if len(problems) > 20 else ""))


def validate_human_sample(out, cfg, rubric):
    """A rejudged experiment must not silently reuse human sheets from a different sample."""
    path = out / "human" / "sample_manifest.json"
    if not (out / "human" / "sample_key.csv").exists():
        return
    if not path.exists():
        raise SystemExit("Human sample has no provenance. Regenerate sheets with make_rating_sheets.py --force.")
    sample = json.loads(path.read_text(encoding="utf-8"))
    with open(out / "human" / "sample_key.csv", encoding="utf-8", newline="") as handle:
        if fingerprint(list(csv.DictReader(handle))) != sample.get("sample_key_sha256"):
            raise SystemExit("Human sample key was changed; restore the original or regenerate sheets.")
    from .io_utils import project_path
    rec = recorded_evaluator(out)
    evaluator_hash = (fingerprint({k: rec.get(k) for k in EVALUATOR_KEYS}) if rec else
                      fingerprint(evaluator_spec(cfg, rubric, load_template(project_path(cfg["judge_template"])))))
    _, responses = load_responses(out)
    if sample["evaluator_sha256"] != evaluator_hash or any(
            key not in responses or response_fingerprint(responses[key]) != value
            for key, value in sample["responses"].items()):
        raise SystemExit("Human sheets belong to older replies/judge settings. Archive them and regenerate with --force.")
