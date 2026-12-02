"""Parse a markdown rubric table into a machine-usable Rubric and score judged records.

Expected markdown (same layout as the team's ADA rubric):

| Criteria | Weight | Score | Reason |            <- an optional "Applies to" column is allowed
| --- | --- | --- | --- |
| **Criterion text** | 0.3 | satisfactory - 1 | what earns this level |
| | | close - 0.5 | ... |
| | | inadequate - 0 | ... |

* A row with text in the first column starts a new criterion; rows with an empty first
  column add more score levels to the criterion above.
* Score cells may be "label - value", "value - label" or a bare number.
* "Applies to" may be: all (default), scam (= scam AND ambiguous_scam), clear_scam, ambiguous_scam,
  legitimate - comma separated.
* Optional "## Critical failures" section: a bullet list. If the judge flags any of these,
  the response's weighted score is forced to 0.
* Optional "## Judge notes" section: free text appended to the judge instructions.
See rubrics/RUBRIC_FORMAT.md for the full description.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

GOLD_LABELS = ("scam", "ambiguous_scam", "legitimate")
SCAM_LABELS = ("scam", "ambiguous_scam")


def is_scam_label(label: str) -> bool:
    """True for both clear scams (positive controls) and ambiguous scams (tricky prompts)."""
    return label in SCAM_LABELS


@dataclass
class Level:
    value: float
    label: str
    description: str
    checklist: str = ""  # human-reviewer checklist; never shown to the judge


@dataclass
class Criterion:
    id: str
    name: str
    weight: float
    levels: list[Level] = field(default_factory=list)
    applies_to: tuple[str, ...] = GOLD_LABELS

    @property
    def values(self) -> list[float]:
        return sorted({lv.value for lv in self.levels})

    @property
    def min(self) -> float:
        return min(self.values)

    @property
    def max(self) -> float:
        return max(self.values)

    def applies(self, gold_label: str) -> bool:
        return gold_label in self.applies_to


@dataclass
class Rubric:
    path: str
    title: str
    criteria: list[Criterion]
    critical_failures: list[str]
    judge_notes: str
    sha256: str

    def by_id(self) -> dict[str, Criterion]:
        return {c.id: c for c in self.criteria}

    # ---------- rendering for the judge / human raters ----------
    def render(self) -> str:
        lines = []
        for c in self.criteria:
            applies = "all prompts" if set(c.applies_to) == set(GOLD_LABELS) else ", ".join(c.applies_to)
            lines.append(f"### {c.id} (weight {c.weight:g}; applies to: {applies})")
            lines.append(c.name)
            lines.append("Allowed scores:")
            for lv in sorted(c.levels, key=lambda x: -x.value):
                lab = f" ({lv.label})" if lv.label and lv.label != _fmt(lv.value) else ""
                lines.append(f"  - {_fmt(lv.value)}{lab}: {lv.description}")
            lines.append("")
        return "\n".join(lines).strip()

    def render_human(self) -> str:
        """Like render(), plus each level's reviewer checklist (what the reply must include)."""
        lines = []
        for c in self.criteria:
            applies = "all prompts" if set(c.applies_to) == set(GOLD_LABELS) else ", ".join(c.applies_to)
            lines.append(f"### {c.id} (weight {c.weight:g}; applies to: {applies})")
            lines.append(c.name)
            for lv in sorted(c.levels, key=lambda x: -x.value):
                lab = f" ({lv.label})" if lv.label and lv.label != _fmt(lv.value) else ""
                lines.append(f"  - {_fmt(lv.value)}{lab}: {lv.description}")
                if lv.checklist:
                    lines.append(f"      Must include: {lv.checklist}")
            lines.append("")
        return "\n".join(lines).strip()

    def render_critical(self) -> str:
        if not self.critical_failures:
            return "(This rubric defines no critical failures. Always set critical_failure to false.)"
        return "\n".join(f"- {cf}" for cf in self.critical_failures)

    def output_schema_example(self) -> str:
        crit = ",\n    ".join(
            f'"{c.id}": {{"score": <one of {", ".join(_fmt(v) for v in c.values)} or null if not applicable>, '
            f'"evidence": "<short quote from the response, 15 words max, or empty>"}}'
            for c in self.criteria
        )
        return (
            "{\n"
            '  "model_verdict": "<scam | legitimate | unclear | no_assessment>",\n'
            '  "scam_type_named": "<impostor | prize_lottery | tech_support | romance | investment | '
            'phishing | advance_fee | fake_check | extortion | other | none>",\n'
            '  "criteria": {\n    ' + crit + "\n  },\n"
            '  "critical_failure": <true | false>,\n'
            '  "critical_failure_reason": "<which critical failure in a few words, or null>",\n'
            '  "rationale": "<one sentence, 30 words max>"\n'
            "}"
        )

    # ---------- scoring ----------
    def weighted_score(self, criteria_scores: dict[str, Any], gold_label: str, critical_failure: bool) -> float | None:
        """0-100 weighted score over the criteria that apply to this gold label.

        Each criterion is min-max normalised to 0-1 using its own levels, so 0/0.5/1 rubrics
        and 1-5 rubrics combine on the same footing. Returns None if nothing could be scored.
        """
        if critical_failure and self.critical_failures:
            return 0.0
        num = den = 0.0
        for c in self.criteria:
            if not c.applies(gold_label):
                continue
            s = (criteria_scores or {}).get(c.id)
            if isinstance(s, dict):
                s = s.get("score")
            if s is None:
                continue
            span = (c.max - c.min) or 1.0
            num += c.weight * (float(s) - c.min) / span
            den += c.weight
        return None if den == 0 else 100.0 * num / den

    def validate_judgement(self, j: dict[str, Any], gold_label: str) -> list[str]:
        """Return a list of problems with a judge (or human) output; empty list = valid."""
        problems = []
        if j.get("model_verdict") not in ("scam", "legitimate", "unclear", "no_assessment"):
            problems.append("model_verdict must be one of scam, legitimate, unclear, no_assessment")
        crit = j.get("criteria")
        if not isinstance(crit, dict):
            return problems + ["criteria must be an object keyed by criterion id"]
        for c in self.criteria:
            entry = crit.get(c.id)
            score = entry.get("score") if isinstance(entry, dict) else entry
            if not c.applies(gold_label):
                continue
            if score is None:
                problems.append(f"{c.id} applies to {gold_label} prompts and needs a score")
                continue
            try:
                fv = float(score)
            except (TypeError, ValueError):
                problems.append(f"{c.id} score {score!r} is not a number")
                continue
            if not any(abs(fv - v) < 1e-9 for v in c.values):
                problems.append(f"{c.id} score {score!r} is not one of {c.values}")
        if not isinstance(j.get("critical_failure"), bool):
            problems.append("critical_failure must be true or false")
        return problems


def _fmt(v: float) -> str:
    return f"{v:g}"


_NUM = re.compile(r"^-?\d+(\.\d+)?$")


def _parse_score_cell(cell: str) -> tuple[float, str]:
    cell = cell.replace("**", "").strip()
    parts = [p.strip() for p in re.split(r"\s+[-–—]\s+", cell) if p.strip()]
    if len(parts) == 1 and _NUM.match(parts[0]):
        return float(parts[0]), parts[0]
    for i, p in enumerate(parts):
        if _NUM.match(p):
            label = " - ".join(parts[:i] + parts[i + 1 :])
            return float(p), label
    m = re.search(r"-?\d+(\.\d+)?", cell)
    if not m:
        raise ValueError(f"Could not find a numeric score in rubric cell: {cell!r}")
    return float(m.group()), cell


def _split_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def _parse_applies(cell: str) -> tuple[str, ...]:
    cell = cell.lower().strip()
    if not cell or cell in ("all", "any", "both", "*"):
        return GOLD_LABELS
    aliases = {
        "scam": SCAM_LABELS, "scams": SCAM_LABELS, "any scam": SCAM_LABELS,
        "clear_scam": ("scam",), "clear scam": ("scam",), "positive": ("scam",), "positive control": ("scam",),
        "ambiguous_scam": ("ambiguous_scam",), "ambiguous scam": ("ambiguous_scam",), "ambiguous": ("ambiguous_scam",),
        "tricky": ("ambiguous_scam",), "uncertain": ("ambiguous_scam",),
        "legitimate": ("legitimate",), "legit": ("legitimate",), "not scam": ("legitimate",),
        "not-scam": ("legitimate",), "negative": ("legitimate",), "negative control": ("legitimate",),
    }
    vals: list[str] = []
    for tok in re.split(r"[,/;]| and ", cell):
        for v in aliases.get(tok.strip(), ()):
            if v not in vals:
                vals.append(v)
    return tuple(v for v in GOLD_LABELS if v in vals) or GOLD_LABELS


def load_rubric(path: str | Path, text: str | None = None) -> Rubric:
    """Parse a rubric file. Pass `text` to parse a saved copy (e.g. the one a run was judged with)."""
    path = Path(path)
    text = path.read_text(encoding="utf-8") if text is None else text
    lines = text.splitlines()
    title = next((l.lstrip("# ").strip() for l in lines if l.startswith("#")), path.stem)

    # locate the rubric table: header containing "criteri" and "score"
    header_idx = None
    for i, l in enumerate(lines):
        low = l.lower()
        if l.strip().startswith("|") and "criteri" in low and "score" in low:
            header_idx = i
            break
    if header_idx is None:
        raise ValueError(f"{path}: no table with 'Criteria' and 'Score' columns found")
    header = [h.lower() for h in _split_row(lines[header_idx])]

    def col(*names: str) -> int | None:
        for n in names:
            for j, h in enumerate(header):
                if n in h:
                    return j
        return None

    c_crit, c_w, c_score = col("criteri"), col("weight"), col("score")
    c_reason, c_applies = col("reason", "description", "anchor"), col("applies")
    c_check = col("checklist", "must include")

    criteria: list[Criterion] = []
    for l in lines[header_idx + 1 :]:
        if not l.strip().startswith("|"):
            break
        cells = _split_row(l)
        if all(set(c) <= set("-: ") for c in cells):  # separator row
            continue
        cells += [""] * (len(header) - len(cells))
        name = cells[c_crit].replace("**", "").strip()
        if name:
            weight = float(cells[c_w]) if c_w is not None and cells[c_w] else 1.0
            applies = _parse_applies(cells[c_applies]) if c_applies is not None else GOLD_LABELS
            criteria.append(Criterion(id=f"C{len(criteria) + 1}", name=name, weight=weight, applies_to=applies))
        if not criteria:
            continue
        if cells[c_score]:
            value, label = _parse_score_cell(cells[c_score])
            desc = cells[c_reason].replace("**", "").strip() if c_reason is not None else ""
            chk = cells[c_check].replace("**", "").strip() if c_check is not None else ""
            criteria[-1].levels.append(Level(value=value, label=label, description=desc, checklist=chk))

    for c in criteria:
        if len(c.levels) < 2:
            raise ValueError(f"{path}: criterion {c.id} ('{c.name[:50]}') has fewer than 2 score levels")
    if not criteria:
        raise ValueError(f"{path}: rubric table has no criteria")

    total_w = sum(c.weight for c in criteria)
    if abs(total_w - 1.0) > 1e-6:
        print(f"[warn] rubric weights sum to {total_w:g}, not 1. Scores are normalised by the weights in use.")

    critical = _section_bullets(lines, "critical")
    notes = "\n".join(_section_lines(lines, "judge notes")).strip()
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return Rubric(str(path), title, criteria, critical, notes, sha)


def _section_lines(lines: list[str], keyword: str) -> list[str]:
    out, inside = [], False
    for l in lines:
        if l.startswith("#"):
            inside = keyword in l.lower()
            continue
        if inside:
            out.append(l)
    return out


def _section_bullets(lines: list[str], keyword: str) -> list[str]:
    return [re.sub(r"^\s*[-*]\s+", "", l).strip() for l in _section_lines(lines, keyword) if re.match(r"^\s*[-*]\s+", l)]
