"""Statistics used by analyze.py.

Design notes
------------
* Repeats of the same prompt are correlated, so confidence intervals use a CLUSTER bootstrap
  that resamples prompts (not individual responses).
* Model comparisons are PAIRED by prompt: Wilcoxon signed-rank on per-prompt mean scores and an
  exact McNemar test on per-prompt majority-vote correctness. Holm correction is applied across
  the family of comparisons reported together.
* Test-retest: Fleiss' kappa treating the repeats as "raters" of the model verdict, plus the share
  of prompts with identical verdicts on every repeat.
* Inter-rater: quadratic-weighted Cohen's kappa for ordinal rubric scores, unweighted for verdicts.
"""
from __future__ import annotations

import math
from collections import Counter
from typing import Callable, Hashable, Sequence

import numpy as np
from scipy import stats as sps


def wilson_ci(successes: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = successes / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def cluster_bootstrap(clusters: dict[Hashable, list[float]], stat: Callable[[list[float]], float] = np.mean,
                      b: int = 2000, seed: int = 680, alpha: float = 0.05) -> tuple[float, float, float]:
    """Point estimate and percentile CI, resampling whole clusters (prompts) with replacement."""
    keys = [k for k, v in clusters.items() if len(v)]
    if not keys:
        return (math.nan, math.nan, math.nan)
    flat = [x for k in keys for x in clusters[k]]
    point = float(stat(flat))
    rng = np.random.default_rng(seed)
    boots = []
    arrs = [clusters[k] for k in keys]
    for _ in range(b):
        idx = rng.integers(0, len(keys), len(keys))
        sample = [x for i in idx for x in arrs[i]]
        boots.append(float(stat(sample)))
    lo, hi = np.percentile(boots, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return (point, float(lo), float(hi))


def paired_bootstrap_diff(a: dict[Hashable, float], b_: dict[Hashable, float], b: int = 2000, seed: int = 680,
                          alpha: float = 0.05) -> tuple[float, float, float]:
    keys = sorted(set(a) & set(b_), key=str)
    if not keys:
        return (math.nan, math.nan, math.nan)
    d = np.array([a[k] - b_[k] for k in keys])
    rng = np.random.default_rng(seed)
    boots = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(b)]
    lo, hi = np.percentile(boots, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return (float(d.mean()), float(lo), float(hi))


def wilcoxon_paired(a: dict[Hashable, float], b_: dict[Hashable, float]) -> dict[str, float]:
    keys = sorted(set(a) & set(b_), key=str)
    x = np.array([a[k] for k in keys], dtype=float)
    y = np.array([b_[k] for k in keys], dtype=float)
    n = len(keys)
    if n == 0:
        return {"n_pairs": 0, "statistic": math.nan, "p_value": math.nan, "median_diff": math.nan}
    d = x - y
    if np.allclose(d, 0):
        return {"n_pairs": n, "statistic": 0.0, "p_value": 1.0, "median_diff": 0.0}
    res = sps.wilcoxon(x, y, zero_method="wilcox", alternative="two-sided")
    return {"n_pairs": n, "statistic": float(res.statistic), "p_value": float(res.pvalue), "median_diff": float(np.median(d))}


def mcnemar_exact(a_correct: dict[Hashable, bool], b_correct: dict[Hashable, bool]) -> dict[str, float]:
    keys = set(a_correct) & set(b_correct)
    b10 = sum(1 for k in keys if a_correct[k] and not b_correct[k])
    b01 = sum(1 for k in keys if b_correct[k] and not a_correct[k])
    n = b10 + b01
    p = 1.0 if n == 0 else float(sps.binomtest(b10, n, 0.5).pvalue)
    return {"n_pairs": len(keys), "a_only_correct": b10, "b_only_correct": b01, "p_value": p}


def holm(pvalues: Sequence[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values (NaNs pass through)."""
    idx = [i for i, p in enumerate(pvalues) if not math.isnan(p)]
    order = sorted(idx, key=lambda i: pvalues[i])
    m = len(order)
    adj = [math.nan] * len(pvalues)
    running = 0.0
    for rank, i in enumerate(order):
        val = min(1.0, (m - rank) * pvalues[i])
        running = max(running, val)
        adj[i] = running
    return adj


def fleiss_kappa(items: list[list[Hashable]]) -> float:
    """items: one list of category labels per subject (all lists same length >= 2)."""
    items = [it for it in items if len(it) >= 2]
    if not items:
        return math.nan
    n = len(items[0])
    items = [it for it in items if len(it) == n]
    cats = sorted({c for it in items for c in it}, key=str)
    if len(cats) < 2:
        return 1.0  # perfect agreement on a single category
    N = len(items)
    counts = np.array([[Counter(it)[c] for c in cats] for it in items], dtype=float)
    p_j = counts.sum(axis=0) / (N * n)
    P_i = ((counts**2).sum(axis=1) - n) / (n * (n - 1))
    P_bar, P_e = P_i.mean(), (p_j**2).sum()
    return 1.0 if math.isclose(P_e, 1.0) else float((P_bar - P_e) / (1 - P_e))


def cohen_kappa(a: Sequence, b: Sequence, weights: str | None = None, categories: Sequence | None = None) -> float:
    """Cohen's kappa; weights=None (nominal), 'linear' or 'quadratic' (ordinal, numeric categories)."""
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None and not (isinstance(x, float) and math.isnan(x))
             and not (isinstance(y, float) and math.isnan(y))]
    if len(pairs) < 2:
        return math.nan
    cats = list(categories) if categories is not None else sorted({v for p in pairs for v in p}, key=lambda v: (str(type(v)), v))
    if len(cats) < 2:
        return 1.0
    index = {c: i for i, c in enumerate(cats)}
    k = len(cats)
    obs = np.zeros((k, k))
    for x, y in pairs:
        obs[index[x], index[y]] += 1
    obs /= obs.sum()
    exp = np.outer(obs.sum(axis=1), obs.sum(axis=0))
    if weights is None:
        w = 1 - np.eye(k)
    else:
        vals = np.array([float(c) for c in cats])
        span = (vals.max() - vals.min()) or 1.0
        diff = np.abs(vals[:, None] - vals[None, :]) / span
        w = diff if weights == "linear" else diff**2
    denom = (w * exp).sum()
    return 1.0 if denom == 0 else float(1 - (w * obs).sum() / denom)


def percent_agreement(a: Sequence, b: Sequence) -> float:
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    return math.nan if not pairs else sum(1 for x, y in pairs if x == y) / len(pairs)
