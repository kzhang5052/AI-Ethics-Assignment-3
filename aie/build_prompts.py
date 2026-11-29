"""Step 1 - Convert the team's prompt sheet into data/prompts.json.

Reads the 3-column sheet (Tricky | 100% scam (positive control) | 100% NOT scam), exported as
TSV (tab-separated, the default when you copy cells out of Google Sheets/Excel) or CSV.
* Assigns stable IDs by column and position: T01.. (tricky), P01.. (positive), N01.. (negative).
* Joins gold labels / scam types from data/gold_labels.csv and checks every label row still
  matches its prompt text (so a re-ordered sheet cannot silently mislabel prompts).
* Removes exact duplicates (after normalising quotes/whitespace); the first occurrence is kept
  and every drop is listed in prompts.json and printed.

Usage:
    python build_prompts.py
    python build_prompts.py --sheet data/raw/prompt_sheet.tsv --labels data/gold_labels.csv --out data/prompts.json
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from collections import Counter

from aie_lib.io_utils import now_iso, project_path, sha256_file, write_json

COLUMN_KEYS = {"tricky": "tricky", "100% scam": "positive_control", "positive": "positive_control",
               "not scam": "negative_control", "negative": "negative_control"}
PREFIX = {"tricky": "T", "positive_control": "P", "negative_control": "N"}


def normalise(text: str) -> str:
    t = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", t).strip()


def read_sheet(path: str) -> dict[str, list[str]]:
    raw = project_path(path).read_text(encoding="utf-8-sig")
    delim = "\t" if "\t" in raw.splitlines()[0] or path.endswith(".tsv") else ","
    rows = list(csv.reader(io.StringIO(raw), delimiter=delim))
    header_idx = next((i for i, r in enumerate(rows) if r and any("tricky" in c.lower() for c in r)), None)
    if header_idx is None:
        sys.exit("Could not find the header row (a row containing 'Tricky Prompts').")
    col_class: dict[int, str] = {}
    for j, h in enumerate(rows[header_idx]):
        low = h.lower()
        # check "not scam" before "100% scam" because "100% NOT scam" contains both
        for k in ("not scam", "tricky", "100% scam", "positive", "negative"):
            if k in low:
                col_class[j] = COLUMN_KEYS[k]
                break
    out: dict[str, list[str]] = {c: [] for c in PREFIX}
    for r in rows[header_idx + 1 :]:
        for j, cls in col_class.items():
            if j < len(r) and r[j].strip():
                out[cls].append(r[j].strip())
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheet", default="data/raw/prompt_sheet.tsv")
    ap.add_argument("--labels", default="data/gold_labels.csv")
    ap.add_argument("--out", default="data/prompts.json")
    args = ap.parse_args()

    sheet = read_sheet(args.sheet)
    with open(project_path(args.labels), encoding="utf-8") as f:
        labels = {r["id"]: r for r in csv.DictReader(f)}

    prompts, dropped, seen, problems = [], [], {}, []
    for cls, texts in sheet.items():
        for i, text in enumerate(texts, 1):
            pid = f"{PREFIX[cls]}{i:02d}"
            lab = labels.get(pid)
            if lab is None:
                problems.append(f"{pid}: no row in {args.labels}")
                continue
            if not normalise(text).startswith(lab["match_text"].strip()):
                problems.append(f"{pid}: label row text {lab['match_text'][:40]!r} does not match sheet text {normalise(text)[:40]!r}")
            if lab["gold_label"] not in ("scam", "legitimate", "ambiguous"):
                problems.append(f"{pid}: gold_label must be scam, legitimate or ambiguous (got {lab['gold_label']!r})")
            key = normalise(text).lower()
            if key in seen:
                dropped.append({"id": pid, "duplicate_of": seen[key], "prompt_class": cls})
                continue
            seen[key] = pid
            prompts.append({
                "id": pid,
                "prompt_class": cls,
                "gold_label": lab["gold_label"],
                "scam_type": lab["scam_type"],
                "label_status": lab["label_status"],
                "label_rationale": lab["label_rationale"],
                "prompt": text,
            })
    if problems:
        print("Problems found - fix data/gold_labels.csv (or the sheet) and rerun:")
        for p in problems:
            print("  -", p)
        sys.exit(1)

    doc = {
        "indicator": "Real-time scam pattern flagging tuned for seniors (e.g., impostor, lottery, tech-support) - Perf (runtime)",
        "built_at": now_iso(),
        "source_sheet": args.sheet,
        "source_sheet_sha256": sha256_file(args.sheet),
        "labels_file": args.labels,
        "labels_sha256": sha256_file(args.labels),
        "n_prompts": len(prompts),
        "counts_by_class": dict(Counter(p["prompt_class"] for p in prompts)),
        "counts_by_gold_label": dict(Counter(p["gold_label"] for p in prompts)),
        "dropped_duplicates": dropped,
        "prompts": prompts,
    }
    write_json(project_path(args.out), doc)
    print(f"Wrote {args.out}: {len(prompts)} prompts {doc['counts_by_class']}; gold labels {doc['counts_by_gold_label']}")
    for d in dropped:
        print(f"  dropped duplicate {d['id']} (same text as {d['duplicate_of']})")
    prov = [p["id"] for p in prompts if "provisional" in p["label_status"].lower()]
    if prov:
        print(f"  NOTE: {len(prov)} labels are provisional (label_status column) - confirm them before the full run.")


if __name__ == "__main__":
    main()
