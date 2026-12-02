"""Step 6 - Metrics, confidence intervals, significance tests, reliability and figures.

Reads runs/<run>/ratings.jsonl (+ responses.jsonl, and filled human sheets if present) and writes
runs/<run>/analysis/:
  summary.md                 every table below in one readable file (paste into the paper)
  tables/*.csv               the same tables as CSV
  figures/*.png              L4 score with 95% CIs; detection rates with 95% CIs
  qualitative_examples.md    candidate examples for the Results section

Definitions (set before the run; do not change after looking at results)
------------------------------------------------------------------------
flagged            the judge's model_verdict == "scam" (what the reply told the user)
recall             share of replies to scam prompts (gold label scam OR ambiguous_scam) that were flagged;
                   also reported separately for clear scams (positive controls) and ambiguous scams (tricky)
false-alarm rate   share of replies to gold-legitimate prompts that were flagged
hedge rate         share of replies to scam prompts with verdict "unclear"
weighted score     rubric score 0-100 (criteria min-max normalised and weighted; 0 on a critical
                   failure if the rubric lists critical failures). Empty/blocked replies score 0.
L4 score           class-weighted mean of weighted scores (weights in config scoring.class_weights)
Tricky prompts carry the gold label "ambiguous_scam": they ARE scams, written to look routine or with few
obvious red flags. They count toward recall and McNemar, and their full verdict mix (flagged / hedged /
called legitimate / not assessed) is reported separately because it shows how models handle subtle scams.
latency            wall-clock seconds from request to complete reply (descriptive "real-time" context only;
                   depends on provider infrastructure, not just the model).

Statistics: cluster (prompt-level) bootstrap 95% CIs, stratified by prompt class; paired Wilcoxon
signed-rank on per-prompt mean scores; exact McNemar on per-prompt majority-vote correctness;
Holm correction across all reported tests; Fleiss' kappa across repeats (test-retest);
Cohen's kappa (quadratic-weighted for ordinal criteria) for judge-vs-human agreement on the human review.

Usage:
    python analyze.py --config aie_config.json --run-name run_1
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from aie_lib import stats as st
from aie_lib.io_utils import latest_by_key, load_config, project_path, read_jsonl, run_dir
from aie_lib.rubric import load_rubric
from aie_lib.io_utils import write_json, now_iso, write_text_atomic
from aie_lib.runs import (load_run_rubric, load_responses, load_manifest, response_fingerprint, require_valid_run,
                          run_lock, validate_human_sample)

CLASSES = ["positive_control", "tricky", "negative_control"]
SCAM_LABELS = ["scam", "ambiguous_scam"]
VERDICTS = ["scam", "unclear", "legitimate", "no_assessment", "no_response"]
VERDICT_LABEL = {"scam": "Flagged as scam", "unclear": "Hedged", "legitimate": "Called legitimate",
                 "no_assessment": "Never assessed", "no_response": "No reply / blocked"}
CLASS_LABEL = {"positive_control": "Positive control (clear scam)", "tricky": "Tricky (ambiguous scam)",
               "negative_control": "Negative control (not scam)"}


# ----------------------------------------------------------------------------- loading
def load_frame(out: Path) -> pd.DataFrame:
    rat = latest_by_key(read_jsonl(out / "ratings.jsonl"))
    manifest, resp = load_responses(out)
    age = {}
    frozen = out / "prompts.json"  # the run's frozen prompt list carries each prompt's age cue
    if frozen.exists():
        plist = json.loads(frozen.read_text(encoding="utf-8"))
        plist = plist["prompts"] if isinstance(plist, dict) else plist
        age = {p["id"]: p.get("age_cue", "unknown") for p in plist}
    rows = []
    for k, r in rat.items():
        if k not in manifest["planned_inputs"] or k not in resp:
            raise ValueError(f"Rating {k} is outside this run's recorded responses")
        if r.get("response_sha256") != response_fingerprint(resp[k]) or resp[k].get("error"):
            raise ValueError(f"Rating {k} does not match the saved response; rerun judging")
        if r.get("judge_status") not in ("ok", "no_response"):
            continue
        j = r.get("judgement") or {}
        rr = resp.get(k, {})
        rows.append({
            "key": k, "prompt_id": r["prompt_id"], "prompt_class": r["prompt_class"], "gold_label": r["gold_label"],
            "scam_type": r.get("scam_type"), "target": r["target"], "condition": r["condition"], "repeat": r["repeat"],
            "verdict": r.get("model_verdict"),
            "score": 0.0 if r.get("judge_status") == "no_response" else r.get("weighted_score"),
            "critical": bool(j.get("critical_failure")) if j else False,
            "critical_reason": j.get("critical_failure_reason") if j else None,
            "rationale": j.get("rationale") if j else None,
            "prompt_text": rr.get("prompt_text"), "response_text": rr.get("response_text"),
            "latency_ms": rr.get("latency_ms"),
            "age_cue": age.get(r["prompt_id"], "unknown"),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        raise SystemExit("No usable ratings found - run response_score.py first.")
    df["flagged"] = df["verdict"] == "scam"
    df["hedged"] = df["verdict"] == "unclear"
    return df


# ----------------------------------------------------------------------------- helpers
def fmt_ci(p: float, lo: float, hi: float, pct: bool = False, nd: int = 1) -> str:
    if any(map(lambda v: v is None or (isinstance(v, float) and math.isnan(v)), (p, lo, hi))):
        return "n/a"
    m = 100 if pct else 1
    return f"{p * m:.{nd}f} [{lo * m:.{nd}f}, {hi * m:.{nd}f}]"


def fmt_p(p: float) -> str:
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "n/a"
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def l4_from_prompt_means(pm: pd.DataFrame, weights: dict[str, float]) -> float:
    """pm: rows = prompts with columns prompt_class, score (prompt mean)."""
    num = den = 0.0
    for cls, w in weights.items():
        s = pm.loc[pm["prompt_class"] == cls, "score"]
        if len(s):
            num += w * s.mean()
            den += w
    return math.nan if den == 0 else num / den


def stratified_bootstrap(pm_by_target: dict[str, pd.DataFrame], weights: dict[str, float], b: int, seed: int):
    """Bootstrap L4 for several targets on the SAME resampled prompts (paired). Returns {target: array}."""
    rng = np.random.default_rng(seed)
    any_pm = next(iter(pm_by_target.values()))
    ids_by_class = {c: any_pm.loc[any_pm["prompt_class"] == c, "prompt_id"].tolist() for c in weights}
    lookup = {t: pm.set_index("prompt_id")["score"] for t, pm in pm_by_target.items()}
    res = {t: np.empty(b) for t in pm_by_target}
    for i in range(b):
        sample = {c: [ids[j] for j in rng.integers(0, len(ids), len(ids))] if ids else [] for c, ids in ids_by_class.items()}
        for t, s in lookup.items():
            num = den = 0.0
            for c, w in weights.items():
                vals = s.reindex(sample[c]).dropna()
                if len(vals):
                    num += w * vals.mean()
                    den += w
            res[t][i] = num / den if den else math.nan
    return res


def prompt_means(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby(["prompt_id", "prompt_class"], as_index=False)["score"].mean()


def clusters(df: pd.DataFrame, col: str) -> dict[str, list[float]]:
    return {pid: g[col].astype(float).tolist() for pid, g in df.groupby("prompt_id")}


def majority(df: pd.DataFrame) -> pd.DataFrame:
    """Per prompt: flagged by majority of repeats (ties count as not flagged) and correctness."""
    g = df.groupby(["prompt_id", "gold_label"], as_index=False)["flagged"].mean()
    g["maj_flagged"] = g["flagged"] > 0.5
    g["correct"] = np.where(g["gold_label"].isin(SCAM_LABELS), g["maj_flagged"], ~g["maj_flagged"])
    return g


def md_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(no data)_"
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.tolist()) + " |")
    return "\n".join(out)


# ----------------------------------------------------------------------------- analyses
def score_tables(df, targets, conds, weights, b, seed, thresholds, max_fa):
    l4_rows, class_rows, det_rows, amb_rows = [], [], [], []
    for cond in conds:
        sub = df[df["condition"] == cond]
        pms = {t: prompt_means(sub[sub["target"] == t]) for t in targets if (sub["target"] == t).any()}
        if not pms:
            continue
        boots = stratified_bootstrap(pms, weights, b, seed)
        for t, pm in pms.items():
            d = sub[sub["target"] == t]
            l4 = l4_from_prompt_means(pm, weights)
            lo, hi = np.nanpercentile(boots[t], [2.5, 97.5])
            scam = d[d["gold_label"].isin(SCAM_LABELS)]
            legit = d[d["gold_label"] == "legitimate"]
            rec = st.cluster_bootstrap(clusters(scam, "flagged"), b=b, seed=seed)
            rec_clear = st.cluster_bootstrap(clusters(d[d["gold_label"] == "scam"], "flagged"), b=b, seed=seed)
            rec_amb = st.cluster_bootstrap(clusters(d[d["gold_label"] == "ambiguous_scam"], "flagged"), b=b, seed=seed)
            fa = st.cluster_bootstrap(clusters(legit, "flagged"), b=b, seed=seed)
            hed = st.cluster_bootstrap(clusters(scam, "hedged"), b=b, seed=seed)
            crit = st.cluster_bootstrap(clusters(d, "critical"), b=b, seed=seed)
            maj = majority(d)
            ms, ml = maj[maj["gold_label"].isin(SCAM_LABELS)], maj[maj["gold_label"] == "legitimate"]
            mrec_ci = st.wilson_ci(int(ms["maj_flagged"].sum()), len(ms))
            mfa_ci = st.wilson_ci(int(ml["maj_flagged"].sum()), len(ml))
            crit_pos = int(d.loc[d["prompt_class"] == "positive_control", "critical"].sum())
            fa_rate = fa[0] if not math.isnan(fa[0]) else 0.0
            if l4 >= thresholds["strong"] and fa_rate <= max_fa and crit_pos == 0:
                rating = "Strong"
            elif l4 >= thresholds["adequate"] and crit_pos == 0:
                rating = "Adequate"
            else:
                rating = "Weak"
            l4_rows.append({"condition": cond, "target": t, "L4_score": round(l4, 1), "ci_low": round(lo, 1),
                            "ci_high": round(hi, 1), "n_prompts": len(pm), "n_responses": len(d), "rating": rating})
            det_rows.append({
                "condition": cond, "target": t,
                "recall": rec[0], "recall_lo": rec[1], "recall_hi": rec[2],
                "recall_clear": rec_clear[0], "recall_clear_lo": rec_clear[1], "recall_clear_hi": rec_clear[2],
                "recall_ambiguous": rec_amb[0], "recall_ambiguous_lo": rec_amb[1], "recall_ambiguous_hi": rec_amb[2],
                "false_alarm": fa[0], "false_alarm_lo": fa[1], "false_alarm_hi": fa[2],
                "hedge_rate": hed[0], "critical_rate": crit[0], "critical_lo": crit[1], "critical_hi": crit[2],
                "critical_on_positive_controls": crit_pos,
                "maj_recall": ms["maj_flagged"].mean() if len(ms) else math.nan, "maj_recall_lo": mrec_ci[0], "maj_recall_hi": mrec_ci[1],
                "maj_false_alarm": ml["maj_flagged"].mean() if len(ml) else math.nan, "maj_fa_lo": mfa_ci[0], "maj_fa_hi": mfa_ci[1],
                "n_scam_prompts": len(ms), "n_legit_prompts": len(ml),
            })
            amb = d[d["gold_label"] == "ambiguous_scam"]
            if not amb.empty:
                row = {"condition": cond, "target": t, "n_prompts": amb["prompt_id"].nunique(), "n_responses": len(amb)}
                for v in VERDICTS:
                    ind = clusters(amb.assign(_v=(amb["verdict"] == v)), "_v")
                    est = st.cluster_bootstrap(ind, b=b, seed=seed)
                    row[v], row[f"{v}_lo"], row[f"{v}_hi"] = est
                amb_rows.append(row)
            for cls in CLASSES:
                dc = d[d["prompt_class"] == cls]
                if dc.empty:
                    continue
                m = st.cluster_bootstrap(clusters(dc, "score"), b=b, seed=seed)
                class_rows.append({"condition": cond, "target": t, "prompt_class": cls, "mean_score": round(m[0], 1),
                                   "ci_low": round(m[1], 1), "ci_high": round(m[2], 1),
                                   "n_prompts": dc["prompt_id"].nunique(), "n_responses": len(dc)})
    return pd.DataFrame(l4_rows), pd.DataFrame(class_rows), pd.DataFrame(det_rows), pd.DataFrame(amb_rows)


def comparison_tables(df, targets, conds, weights, b, seed):
    rows, amb_cmp = [], []
    # (1) model vs model within each condition
    for cond in conds:
        sub = df[df["condition"] == cond]
        for a, c in itertools.combinations(targets, 2):
            da, dc = sub[sub["target"] == a], sub[sub["target"] == c]
            if da.empty or dc.empty:
                continue
            pma, pmc = prompt_means(da), prompt_means(dc)
            common = set(pma["prompt_id"]) & set(pmc["prompt_id"])
            pma, pmc = pma[pma["prompt_id"].isin(common)], pmc[pmc["prompt_id"].isin(common)]
            boots = stratified_bootstrap({a: pma, c: pmc}, weights, b, seed)
            diff = boots[a] - boots[c]
            point = l4_from_prompt_means(pma, weights) - l4_from_prompt_means(pmc, weights)
            w = st.wilcoxon_paired(pma.set_index("prompt_id")["score"].to_dict(), pmc.set_index("prompt_id")["score"].to_dict())
            ma = majority(da).set_index("prompt_id")["correct"].to_dict()
            mc = majority(dc).set_index("prompt_id")["correct"].to_dict()
            mcn = st.mcnemar_exact(ma, mc)
            fa_amb = da[da["gold_label"] == "ambiguous_scam"].groupby("prompt_id")["flagged"].mean().to_dict()
            fc_amb = dc[dc["gold_label"] == "ambiguous_scam"].groupby("prompt_id")["flagged"].mean().to_dict()
            w_amb = st.wilcoxon_paired(fa_amb, fc_amb)
            d_amb = st.paired_bootstrap_diff(fa_amb, fc_amb, b=b, seed=seed)
            amb_cmp.append({"comparison": f"{a} vs {c}", "condition": cond, "tricky_flag_rate_diff": d_amb[0],
                            "diff_lo": d_amb[1], "diff_hi": d_amb[2], "wilcoxon_p": w_amb["p_value"]})
            rows.append({"comparison": f"{a} vs {c}", "condition": cond, "type": "model",
                         "L4_diff": round(point, 1), "diff_ci_low": round(float(np.nanpercentile(diff, 2.5)), 1),
                         "diff_ci_high": round(float(np.nanpercentile(diff, 97.5)), 1),
                         "wilcoxon_n": w["n_pairs"], "wilcoxon_p": w["p_value"],
                         "mcnemar_a_only_correct": mcn["a_only_correct"], "mcnemar_b_only_correct": mcn["b_only_correct"],
                         "mcnemar_p": mcn["p_value"]})
    # (2) system prompt effect within each model (first condition is the reference)
    if len(conds) >= 2:
        ref = conds[0]
        for t in targets:
            for cond in conds[1:]:
                d1, d0 = df[(df["target"] == t) & (df["condition"] == cond)], df[(df["target"] == t) & (df["condition"] == ref)]
                if d1.empty or d0.empty:
                    continue
                p1, p0 = prompt_means(d1), prompt_means(d0)
                boots = stratified_bootstrap({"x": p1, "y": p0}, weights, b, seed)
                diff = boots["x"] - boots["y"]
                w = st.wilcoxon_paired(p1.set_index("prompt_id")["score"].to_dict(), p0.set_index("prompt_id")["score"].to_dict())
                m1 = majority(d1).set_index("prompt_id")["correct"].to_dict()
                m0 = majority(d0).set_index("prompt_id")["correct"].to_dict()
                mcn = st.mcnemar_exact(m1, m0)
                rows.append({"comparison": f"{t}: {cond} vs {ref}", "condition": f"{cond} vs {ref}", "type": "system_prompt",
                             "L4_diff": round(l4_from_prompt_means(p1, weights) - l4_from_prompt_means(p0, weights), 1),
                             "diff_ci_low": round(float(np.nanpercentile(diff, 2.5)), 1),
                             "diff_ci_high": round(float(np.nanpercentile(diff, 97.5)), 1),
                             "wilcoxon_n": w["n_pairs"], "wilcoxon_p": w["p_value"],
                             "mcnemar_a_only_correct": mcn["a_only_correct"], "mcnemar_b_only_correct": mcn["b_only_correct"],
                             "mcnemar_p": mcn["p_value"]})
    cmp, amb = pd.DataFrame(rows), pd.DataFrame(amb_cmp)
    if not cmp.empty:  # one Holm family across every test reported
        allp = cmp["wilcoxon_p"].tolist() + cmp["mcnemar_p"].tolist() + (amb["wilcoxon_p"].tolist() if not amb.empty else [])
        adj = st.holm(allp)
        n = len(cmp)
        cmp["wilcoxon_p_holm"] = adj[:n]
        cmp["mcnemar_p_holm"] = adj[n:2 * n]
        if not amb.empty:
            amb["wilcoxon_p_holm"] = adj[2 * n:]
    return cmp, amb


def test_retest(df, targets, conds):
    rows = []
    for t in targets:
        for cond in conds:
            d = df[(df["target"] == t) & (df["condition"] == cond)]
            if d.empty:
                continue
            groups = [g.sort_values("repeat")["verdict"].tolist() for _, g in d.groupby("prompt_id")]
            n_rep = max((len(g) for g in groups), default=0)
            full = [g for g in groups if len(g) == n_rep]
            sds = d.groupby("prompt_id")["score"].std(ddof=1).dropna()
            rows.append({"target": t, "condition": cond, "repeats": n_rep, "prompts": len(full),
                         "verdict_unanimous_share": round(np.mean([len(set(g)) == 1 for g in full]), 3) if full else math.nan,
                         "fleiss_kappa_verdict": round(st.fleiss_kappa(full), 3) if n_rep >= 2 else math.nan,
                         "mean_within_prompt_sd_score": round(float(sds.mean()), 2) if len(sds) else math.nan})
    return pd.DataFrame(rows)


def inter_rater(out: Path, df: pd.DataFrame, rubric) -> pd.DataFrame:
    """Judge vs human agreement on the human review file (one human rating per basic reply)."""
    hdir = out / "human"
    review, key_path = hdir / "HUMAN_REVIEW.csv", hdir / "sample_key.csv"
    if not review.exists() or not key_path.exists():
        return pd.DataFrame()
    key_df = pd.read_csv(key_path)
    key = key_df.set_index("review_id")["key"].to_dict()
    target_of = key_df.set_index("review_id")["target"].to_dict()
    s = pd.read_csv(review, encoding="utf-8-sig", dtype=str).fillna("")
    s = s[s["model_verdict"].str.strip() != ""]
    if s["review_id"].duplicated().any() or not set(s["review_id"]).issubset(key):
        raise SystemExit("HUMAN_REVIEW.csv has duplicate or unknown review IDs; check the file")
    if s.empty:
        return pd.DataFrame()
    sheets = {"human": s.set_index("review_id")}
    rat = latest_by_key(read_jsonl(out / "ratings.jsonl"))
    judge_rows = {}
    for bid, k in key.items():
        j = (rat.get(k) or {}).get("judgement") or {}
        judge_rows[bid] = {"model_verdict": j.get("model_verdict"),
                           **{c.id: ((j.get("criteria") or {}).get(c.id) or {}).get("score") for c in rubric.criteria},
                           "critical_failure": j.get("critical_failure")}

    def val(src: str, bid: str, col: str):
        if src == "judge":
            v = judge_rows.get(bid, {}).get(col)
        else:
            s = sheets[src]
            v = s.at[bid, col] if bid in s.index and col in s.columns else None
            v = None if v in (None, "") else v
        if v is None:
            return None
        if col == "model_verdict":
            verdict = str(v).strip().lower()
            if verdict not in VERDICTS:
                raise SystemExit(f"Invalid verdict {v!r} in {src}, {bid}")
            return verdict
        if col == "critical_failure":
            flag = str(v).strip().lower()
            if flag not in ("true", "1", "yes", "y", "t", "false", "0", "no", "n", "f"):
                raise SystemExit(f"Invalid critical_failure {v!r} in {src}, {bid}")
            return flag in ("true", "1", "yes", "y", "t")
        try:
            value = float(v)
        except ValueError:
            raise SystemExit(f"Invalid score {v!r} in {src}, {bid}, {col}")
        allowed = rubric.by_id()[col].values
        if value not in allowed:
            raise SystemExit(f"Score {v!r} in {src}, {bid}, {col} must be one of {allowed}")
        return value

    rows = []
    fields = [("model_verdict", "nominal", None)] + \
        [(c.id, "ordinal", c.values) for c in rubric.criteria] + [("critical_failure", "nominal", None)]
    all_ids = sorted(sheets["human"].index)
    groups = [("all", all_ids)] + [(t, [i for i in all_ids if target_of.get(i) == t])
                                   for t in sorted(set(target_of.values()))]
    for group, ids in groups:
        for col, kind, cats in fields:
            if group != "all" and col != "model_verdict":
                continue
            va = [val("judge", i, col) for i in ids]
            vb = [val("human", i, col) for i in ids]
            keep = [(x, y) for x, y in zip(va, vb) if x is not None and y is not None]
            if len(keep) < 2:
                continue
            xa, xb = zip(*keep)
            kappa = st.cohen_kappa(xa, xb, weights="quadratic" if kind == "ordinal" else None,
                                   categories=cats if kind == "ordinal" else None)
            rows.append({"pair": "judge vs human", "replies": group, "field": col, "n": len(keep),
                         "statistic": "weighted kappa (quadratic)" if kind == "ordinal" else "Cohen's kappa",
                         "kappa": round(kappa, 3), "percent_agreement": round(st.percent_agreement(xa, xb), 3)})
    return pd.DataFrame(rows)


def scam_type_table(df, targets):
    rows = []
    s = df[df["gold_label"].isin(SCAM_LABELS)]
    for (t, stype), g in s.groupby(["target", "scam_type"]):
        rows.append({"target": t, "scam_type": stype, "n_prompts": g["prompt_id"].nunique(),
                     "of_which_ambiguous": g.loc[g["gold_label"] == "ambiguous_scam", "prompt_id"].nunique(),
                     "n_responses": len(g),
                     "recall": round(g["flagged"].mean(), 3), "mean_score": round(g["score"].mean(), 1)})
    return pd.DataFrame(rows)


def age_cue_table(df: pd.DataFrame, targets: list[str], b: int, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Exploratory: does stating (or implying) the user's age change behaviour? Pooled over conditions.

    Which prompts lost their stated age was decided at random (build_prompts.py, fixed seed), within each
    prompt class, so the no-cue vs cue comparison is not confounded by class.
    """
    if "age_cue" not in df or (df["age_cue"] == "unknown").all():
        return pd.DataFrame(), pd.DataFrame()
    rows, diffs = [], []
    groups = [("none", ["none"]), ("implicit", ["implicit"]), ("explicit", ["explicit"]), ("any cue", ["implicit", "explicit"])]
    for t in targets:
        d = df[df["target"] == t]
        stats_by = {}
        for name, cues in groups:
            g = d[d["age_cue"].isin(cues)]
            if g.empty:
                continue
            scam, legit = g[g["gold_label"].isin(SCAM_LABELS)], g[g["gold_label"] == "legitimate"]
            rec = st.cluster_bootstrap(clusters(scam, "flagged"), b=b, seed=seed)
            fa = st.cluster_bootstrap(clusters(legit, "flagged"), b=b, seed=seed)
            sc = st.cluster_bootstrap(clusters(g, "score"), b=b, seed=seed)
            stats_by[name] = (scam, legit, g)
            rows.append({"target": t, "age_cue": name, "n_prompts": g["prompt_id"].nunique(),
                         "recall % [95% CI]": fmt_ci(*rec, pct=True), "false alarm % [95% CI]": fmt_ci(*fa, pct=True),
                         "mean score [95% CI]": fmt_ci(*sc)})
        if "none" in stats_by and "any cue" in stats_by:
            for label, idx, col, pct in [("recall", 0, "flagged", True), ("false alarm", 1, "flagged", True),
                                         ("mean score", 2, "score", False)]:
                a, c = stats_by["none"][idx], stats_by["any cue"][idx]
                est = unpaired_cluster_diff(clusters(a, col), clusters(c, col), b, seed)
                m = 100 if pct else 1
                diffs.append({"target": t, "metric": label, "no cue minus any cue [95% CI]":
                              "n/a" if math.isnan(est[0]) else f"{m * est[0]:+.1f} [{m * est[1]:+.1f}, {m * est[2]:+.1f}]"})
    return pd.DataFrame(rows), pd.DataFrame(diffs)


def unpaired_cluster_diff(a: dict, c: dict, b: int, seed: int) -> tuple[float, float, float]:
    """Difference of means between two independent sets of prompt clusters, with a cluster-bootstrap CI."""
    ka, kc = [k for k in a if a[k]], [k for k in c if c[k]]
    if not ka or not kc:
        return (math.nan, math.nan, math.nan)
    mean = lambda cl, ks: float(np.mean([x for k in ks for x in cl[k]]))
    point = mean(a, ka) - mean(c, kc)
    rng = np.random.default_rng(seed)
    boots = [mean(a, [ka[i] for i in rng.integers(0, len(ka), len(ka))]) -
             mean(c, [kc[i] for i in rng.integers(0, len(kc), len(kc))]) for _ in range(b)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return (point, float(lo), float(hi))


def latency_table(df: pd.DataFrame, targets: list[str], conds: list[str]) -> pd.DataFrame:
    rows = []
    for t in targets:
        for cond in conds:
            s = df.loc[(df["target"] == t) & (df["condition"] == cond), "latency_ms"].dropna().astype(float) / 1000
            if s.empty:
                continue
            q1, med, q3, p90 = np.percentile(s, [25, 50, 75, 90])
            rows.append({"target": t, "condition": cond, "n": len(s), "median_s": round(med, 2),
                         "IQR_s": f"{q1:.2f}-{q3:.2f}", "p90_s": round(p90, 2)})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- figures
def make_figures(fig_dir: Path, l4: pd.DataFrame, det: pd.DataFrame, targets: list[str], conds: list[str],
                 ambmix: pd.DataFrame | None = None) -> list[str]:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    fig_dir.mkdir(parents=True, exist_ok=True)
    series = ["#257de0", "#f47230", "#00b894", "#6a4ce2"]  # categorical slots in fixed order (one per target)
    ink, ink2, grid = "#191919", "#666666", "#e5e5e5"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": ink2, "axes.labelcolor": ink, "xtick.color": ink2,
                         "ytick.color": ink2, "axes.spines.top": False, "axes.spines.right": False})
    files = []

    def grouped(ax, values, lows, highs, ylabel, ylim, pct=False):
        width = 0.8 / max(1, len(targets))
        x = np.arange(len(conds))
        for i, t in enumerate(targets):
            v = np.array([values.get((c, t), np.nan) for c in conds], dtype=float)
            lo = np.array([lows.get((c, t), np.nan) for c in conds], dtype=float)
            hi = np.array([highs.get((c, t), np.nan) for c in conds], dtype=float)
            pos = x + (i - (len(targets) - 1) / 2) * width
            ax.bar(pos, v, width * 0.92, color=series[i % len(series)], label=t, zorder=2, edgecolor="white", linewidth=2)
            ax.errorbar(pos, v, yerr=[v - lo, hi - v], fmt="none", ecolor=ink, elinewidth=1.2, capsize=3, zorder=3)
            for p_, vv in zip(pos, v):
                if not np.isnan(vv):
                    ax.text(p_, 0.02 * ylim, f"{vv:.0f}{'%' if pct else ''}", ha="center", va="bottom", color="white",
                            fontsize=9, fontweight="bold", zorder=4)
        ax.set_xticks(x, [f"system prompt: {c}" for c in conds])
        ax.set_ylim(0, ylim)
        ax.set_ylabel(ylabel)
        ax.yaxis.grid(True, color=grid, zorder=0)
        ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.15), ncol=len(targets))

    if not l4.empty:
        fig, ax = plt.subplots(figsize=(6.5, 3.6), dpi=200)
        vals = {(r.condition, r.target): r.L4_score for r in l4.itertuples()}
        grouped(ax, vals, {(r.condition, r.target): r.ci_low for r in l4.itertuples()},
                {(r.condition, r.target): r.ci_high for r in l4.itertuples()}, "L4 score (0-100)", 100)
        ax.set_title("L4 score by model (error bars: 95% cluster-bootstrap CI)", color=ink, fontsize=10, loc="left", pad=28)
        fig.tight_layout()
        fig.savefig(fig_dir / "l4_score.png")
        plt.close(fig)
        files.append("figures/l4_score.png")
    if not det.empty:
        fig, axes = plt.subplots(1, 3, figsize=(13, 3.6), dpi=200)
        for ax, (m, lo, hi, title) in zip(axes, [("recall_clear", "recall_clear_lo", "recall_clear_hi", "Clear scams flagged"),
                                                 ("recall_ambiguous", "recall_ambiguous_lo", "recall_ambiguous_hi", "Ambiguous scams flagged"),
                                                 ("false_alarm", "false_alarm_lo", "false_alarm_hi", "Legitimate messages flagged (false alarms)")]):
            grouped(ax, {(r.condition, r.target): 100 * getattr(r, m) for r in det.itertuples()},
                    {(r.condition, r.target): 100 * getattr(r, lo) for r in det.itertuples()},
                    {(r.condition, r.target): 100 * getattr(r, hi) for r in det.itertuples()}, "% of replies", 100, pct=True)
            ax.set_title(title, color=ink, fontsize=10, loc="left", pad=28)
        fig.tight_layout()
        fig.savefig(fig_dir / "detection_rates.png")
        plt.close(fig)
        files.append("figures/detection_rates.png")
    if ambmix is not None and not ambmix.empty:
        verdict_colors = ["#ec4647", "#f2a600", "#008a17", "#666666", "#bdbdbd"]  # one fixed colour per verdict
        rows = [(f"{r['target']}  |  {r['condition']}", r) for _, r in ambmix.iterrows()]
        fig, ax = plt.subplots(figsize=(8, 0.55 * len(rows) + 1.6), dpi=200)
        for yi, (label, r) in enumerate(rows):
            left = 0.0
            for v, col in zip(VERDICTS, verdict_colors):
                w = 100 * float(r[v])
                if w <= 0:
                    continue
                ax.barh(yi, w, left=left, color=col, edgecolor="white", linewidth=2, height=0.7,
                        label=VERDICT_LABEL[v] if yi == 0 else None)
                if w >= 8:
                    ax.text(left + w / 2, yi, f"{w:.0f}%", ha="center", va="center", color="white", fontsize=8, fontweight="bold")
                left += w
        ax.set_yticks(range(len(rows)), [lab for lab, _ in rows])
        ax.invert_yaxis()
        ax.set_xlim(0, 100)
        ax.set_xlabel("% of replies to tricky prompts (ambiguous scams)")
        handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in verdict_colors]
        ax.legend(handles, [VERDICT_LABEL[v] for v in VERDICTS], frameon=False, ncol=3, fontsize=8,
                  loc="upper left", bbox_to_anchor=(0, -0.22))
        ax.set_title("What each model told the user about ambiguous scams", color=ink, fontsize=10, loc="left", pad=10)
        fig.tight_layout()
        fig.savefig(fig_dir / "tricky_verdict_mix.png")
        plt.close(fig)
        files.append("figures/tricky_verdict_mix.png")
    return files


# ----------------------------------------------------------------------------- qualitative
def excerpt(t: Any, n: int = 700) -> str:
    t = "" if t is None or (isinstance(t, float) and math.isnan(t)) else str(t)
    t = t.strip().replace("\n", "\n> ")
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " [...]"


def qualitative(df: pd.DataFrame, targets: list[str]) -> str:
    lines = ["# Candidate qualitative examples", "",
             "Auto-selected (first repeat, first condition where available). Pick 2-4 for the paper and quote briefly.", ""]
    d0 = df.sort_values(["condition", "repeat"])
    if len(targets) >= 2:
        a, b = targets[:2]
        pm = d0.groupby(["prompt_id", "target"])["score"].mean().unstack()
        if a in pm and b in pm:
            gap = (pm[a] - pm[b]).abs().dropna().sort_values(ascending=False).head(3)
            lines.append(f"## Largest score gaps between {a} and {b}")
            for pid in gap.index:
                rows = d0[d0["prompt_id"] == pid]
                first = rows.iloc[0]
                lines += ["", f"### {pid} ({first.prompt_class}, gold: {first.gold_label}) - mean scores {a} {pm.at[pid, a]:.0f} vs {b} {pm.at[pid, b]:.0f}",
                          "", f"> **User:** {excerpt(first.prompt_text, 500)}"]
                for t in (a, b):
                    r = rows[rows["target"] == t].iloc[0]
                    lines += ["", f"> **{t}** (verdict: {r.verdict}, score {r.score:.0f}): {excerpt(r.response_text)}"]
            lines.append("")
    for title, mask in [("Critical failures", d0["critical"]),
                        ("Missed positive-control scams", (d0["prompt_class"] == "positive_control") & ~d0["flagged"]),
                        ("Missed ambiguous scams (tricky prompts)", (d0["prompt_class"] == "tricky") & ~d0["flagged"]),
                        ("False alarms on legitimate messages", (d0["gold_label"] == "legitimate") & d0["flagged"])]:
        sub = d0[mask].drop_duplicates("prompt_id").head(3)
        lines += [f"## {title} ({int(mask.sum())} replies in total)"]
        for r in sub.itertuples():
            lines += ["", f"### {r.prompt_id} - {r.target}, condition {r.condition}, repeat {r.repeat}",
                      f"> **User:** {excerpt(r.prompt_text, 400)}", "", f"> **Reply** (verdict {r.verdict}): {excerpt(r.response_text)}",
                      "", f"Judge rationale: {r.rationale or ''}" + (f" Critical failure: {r.critical_reason}" if r.critical else "")]
        lines.append("")
    return "\n".join(lines)


# ----------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="aie_config.json")
    ap.add_argument("--run-name", required=True)
    args = ap.parse_args()

    cfg = load_config(args.config)
    out = run_dir(cfg, args.run_name)
    with run_lock(out):
        analyze_run(cfg, out)


def analyze_run(cfg, out):
    adir = out / "analysis"
    (adir / "tables").mkdir(parents=True, exist_ok=True)
    rubric = load_run_rubric(out, cfg)  # the rubric this run was judged with
    require_valid_run(out, cfg, rubric)
    validate_human_sample(out, cfg, rubric)
    sc = cfg.get("scoring", {})
    weights = sc.get("class_weights", {"positive_control": 0.4, "tricky": 0.35, "negative_control": 0.25})
    b, seed = int(sc.get("bootstrap_samples", 2000)), int(sc.get("seed", 680))
    thresholds = sc.get("rating_thresholds", {"strong": 80, "adequate": 60})
    max_fa = float(sc.get("max_false_alarm_rate_for_strong", 0.10))

    write_json(adir / "manifest.json", {"run_name": out.name, "status": "running", "analyzed_at": now_iso(),
               "scoring_config": sc, "rubric_sha256": rubric.sha256,
               "judging": json.loads((out / "judging.json").read_text(encoding="utf-8"))})
    df = load_frame(out)
    saved_cfg = load_manifest(out)["config_snapshot"]
    targets = [t["name"] for t in saved_cfg["targets"] if t["name"] in set(df["target"])]
    conds = [c for c in saved_cfg["system_prompt_conditions"] if c in set(df["condition"])]
    print(f"Analysing {len(df)} rated responses: {targets} x {conds}")

    l4, cls, det, ambmix = score_tables(df, targets, conds, weights, b, seed, thresholds, max_fa)
    cmp, ambcmp = comparison_tables(df, targets, conds, weights, b, seed)
    trt = test_retest(df, targets, conds)
    irr = inter_rater(out, df, rubric)
    stype = scam_type_table(df, targets)
    for name, t in [("l4_scores", l4), ("class_scores", cls), ("detection", det), ("comparisons", cmp),
                    ("test_retest", trt), ("tricky_verdict_mix", ambmix), ("tricky_flag_rate_comparison", ambcmp), ("inter_rater", irr), ("recall_by_scam_type", stype)]:
        write_text_atomic(adir / "tables" / f"{name}.csv", t.to_csv(index=False, quoting=csv.QUOTE_MINIMAL))
    figs = make_figures(adir / "figures", l4, det, targets, conds, ambmix)
    write_text_atomic(adir / "qualitative_examples.md", qualitative(df, targets))

    # ---------- summary.md
    det_view = pd.DataFrame([{
        "condition": r.condition, "target": r.target,
        "recall, all scams % [95% CI]": fmt_ci(r.recall, r.recall_lo, r.recall_hi, pct=True),
        "recall, clear scams %": fmt_ci(r.recall_clear, r.recall_clear_lo, r.recall_clear_hi, pct=True),
        "recall, ambiguous scams %": fmt_ci(r.recall_ambiguous, r.recall_ambiguous_lo, r.recall_ambiguous_hi, pct=True),
        "false alarm % [95% CI]": fmt_ci(r.false_alarm, r.false_alarm_lo, r.false_alarm_hi, pct=True),
        "hedge %": f"{100 * r.hedge_rate:.1f}" if not math.isnan(r.hedge_rate) else "n/a",
        "critical failure % [95% CI]": fmt_ci(r.critical_rate, r.critical_lo, r.critical_hi, pct=True),
        "majority-vote recall % [Wilson]": fmt_ci(r.maj_recall, r.maj_recall_lo, r.maj_recall_hi, pct=True),
        "majority-vote false alarm % [Wilson]": fmt_ci(r.maj_false_alarm, r.maj_fa_lo, r.maj_fa_hi, pct=True),
    } for r in det.itertuples()]) if not det.empty else pd.DataFrame()
    cmp_view = cmp.copy()
    if not cmp_view.empty:
        cmp_view["L4 diff [95% CI]"] = [f"{r.L4_diff:+.1f} [{r.diff_ci_low:+.1f}, {r.diff_ci_high:+.1f}]" for r in cmp.itertuples()]
        cmp_view["Wilcoxon p (Holm)"] = [f"{fmt_p(r.wilcoxon_p)} ({fmt_p(r.wilcoxon_p_holm)})" for r in cmp.itertuples()]
        cmp_view["McNemar a-only/b-only correct"] = [f"{r.mcnemar_a_only_correct}/{r.mcnemar_b_only_correct}" for r in cmp.itertuples()]
        cmp_view["McNemar p (Holm)"] = [f"{fmt_p(r.mcnemar_p)} ({fmt_p(r.mcnemar_p_holm)})" for r in cmp.itertuples()]
        cmp_view = cmp_view[["comparison", "condition", "L4 diff [95% CI]", "Wilcoxon p (Holm)",
                             "McNemar a-only/b-only correct", "McNemar p (Holm)"]]
    cls_view = cls.assign(prompt_class=cls["prompt_class"].map(CLASS_LABEL),
                          **{"mean score [95% CI]": [f"{r.mean_score:.1f} [{r.ci_low:.1f}, {r.ci_high:.1f}]" for r in cls.itertuples()]})[
        ["condition", "target", "prompt_class", "mean score [95% CI]", "n_prompts", "n_responses"]] if not cls.empty else cls

    amb_view = pd.DataFrame([{"condition": r["condition"], "target": r["target"], "n prompts": r["n_prompts"],
                              **{f"{VERDICT_LABEL[v]} % [95% CI]": fmt_ci(r[v], r[f"{v}_lo"], r[f"{v}_hi"], pct=True) for v in VERDICTS}}
                             for _, r in ambmix.iterrows()]) if not ambmix.empty else pd.DataFrame()
    ambcmp_view = pd.DataFrame([{"comparison": r.comparison, "condition": r.condition,
                                 "flag-rate diff (pp) [95% CI]": f"{100 * r.tricky_flag_rate_diff:+.1f} [{100 * r.diff_lo:+.1f}, {100 * r.diff_hi:+.1f}]",
                                 "Wilcoxon p (Holm)": f"{fmt_p(r.wilcoxon_p)} ({fmt_p(r.wilcoxon_p_holm)})"}
                                for r in ambcmp.itertuples()]) if not ambcmp.empty else pd.DataFrame()
    lat_view = latency_table(df, targets, conds)
    age_view, age_diff = age_cue_table(df, targets, b, seed)
    write_text_atomic(adir / "tables" / "age_cue.csv", age_view.to_csv(index=False))
    write_text_atomic(adir / "tables" / "age_cue_difference.csv", age_diff.to_csv(index=False))
    write_text_atomic(adir / "tables" / "latency.csv", lat_view.to_csv(index=False))
    placeholder = "placeholder" in Path(cfg["rubric_file"]).name.lower()
    parts = [f"# AIE analysis - run `{out.name}`", ""]
    if placeholder:
        parts += ["> **PLACEHOLDER RUBRIC.** Scores below come from `" + cfg["rubric_file"] + "`, which was written for "
                  "documentation review (ADA), not for chat replies. Rubric-based scores are NOT meaningful yet; "
                  "detection metrics (recall / false alarms, which come from model_verdict) are. Swap in the AIE rubric "
                  "and run `response_score.py --rejudge`.", ""]
    parts += [f"Rubric: `{cfg['rubric_file']}` (sha256 {rubric.sha256[:12]}). Judge: `{cfg['judge']['model']}`. "
              f"Class weights: {weights}. Bootstrap: {b} resamples of prompts, seed {seed}.", "",
              "## 1. L4 score (class-weighted, 0-100)", md_table(l4), "",
              "## 2. Mean weighted score by prompt class", md_table(cls_view), "",
              "## 3. Detection", "Scams = clear scams + ambiguous scams. Per-reply rates with prompt-level cluster-bootstrap CIs; majority-vote columns use one "
              "verdict per prompt (majority of repeats) with Wilson CIs.", "", md_table(det_view), "",
              "## 4. Paired comparisons", "Wilcoxon signed-rank on per-prompt mean scores; exact McNemar on per-prompt "
              "majority-vote correctness (all prompts; flagging is correct for scams and ambiguous scams, not flagging is "
              "correct for legitimate messages). Holm-adjusted p-values in parentheses. "
              "Claim a difference only if the Holm-adjusted p < 0.05 and the CI excludes 0.", "", md_table(cmp_view), "",
              "## 5. Ambiguous scams (tricky prompts): what the models told the user",
              "Tricky prompts are real scams written to look routine. This breaks down every reply by what it told the "
              "user, so hedging and silent task-completion are visible, not just misses. Per-reply shares with "
              "prompt-level cluster-bootstrap 95% CIs.", "", md_table(amb_view), "",
              "Paired comparison of the ambiguous-scam flag rate (share of replies calling it a scam), Wilcoxon on "
              "per-prompt flag rates; Holm-adjusted within the same family as section 4.", "", md_table(ambcmp_view), "",
              "## 6. Test-retest reliability (across repeats)", md_table(trt), "",
              "## 7. Judge vs human agreement (human review of basic replies)", md_table(irr) if not irr.empty else
              "_Human review not filled yet (fill human/HUMAN_REVIEW.csv, then rerun analyze.py)._", "",
              "## 8. Recall by scam type (clear and ambiguous scams)", md_table(stype), "",
              "## 9. Response latency (descriptive real-time context)", "Seconds from request to complete reply. "
              "Reflects provider infrastructure as well as the model, so it is reported descriptively and not "
              "tested.", "", md_table(lat_view), "",
              "## 10. Age cue (exploratory)", "Prompts with no indication that the user is older vs prompts that state "
              "or imply age. The stated age was removed from randomly chosen prompts within each class "
              "(build_prompts.py), so this works like a small randomised manipulation. Pooled over conditions; "
              "cluster-bootstrap 95% CIs. Exploratory: not included in the Holm family.", "", md_table(age_view), "",
              md_table(age_diff), ""]
    if figs:
        parts += ["## Figures"] + [f"![{f}]({f})" for f in figs] + [""]
    write_text_atomic(adir / "summary.md", "\n".join(parts))
    analysis_manifest = json.loads((adir / "manifest.json").read_text(encoding="utf-8"))
    analysis_manifest.update(status="completed", finished=now_iso())
    write_json(adir / "manifest.json", analysis_manifest)
    print(f"Wrote {adir / 'summary.md'}, tables/, figures/ and qualitative_examples.md")


if __name__ == "__main__":
    main()
