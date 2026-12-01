"""Step 1 - Convert the team's prompt sheet into data/prompts.json.

Reads the 3-column sheet (Tricky | 100% scam (positive control) | 100% NOT scam), exported as
TSV (tab-separated, the default when you copy cells out of Google Sheets/Excel) or CSV.
* Assigns stable IDs by column and position: T01.. (tricky), P01.. (positive), N01.. (negative).
* Joins gold labels / scam types from data/gold_labels.csv and checks every label row still
  matches its prompt text (so a re-ordered sheet cannot silently mislabel prompts).
* Removes exact duplicates (after normalising quotes/whitespace); the first occurrence is kept
  and every drop is listed in prompts.json and printed.

Adding or changing prompts:
    1. Paste the updated 3-column sheet into data/raw/prompt_sheet.tsv (copy the cells, header row included,
       from Google Sheets/Excel and paste into the file; that gives tab-separated text).
    2. python build_prompts.py --sync-labels   # adds a label row for every new prompt (gold label from its
                                               # column); existing labels are kept, matched by prompt text
    3. Optionally fill in scam_type for new rows in data/gold_labels.csv, then run step 2 again.

Usage:
    python build_prompts.py
    python build_prompts.py --sheet data/raw/prompt_sheet.tsv --labels data/gold_labels.csv --out data/prompts.json
"""
from __future__ import annotations

import argparse
import csv
import random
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


# ---------------------------------------------------------------- age cues
# "Explicit" = the user states their age ("I'm 75"). "Implicit" = the text otherwise signals an older user
# (grandchildren, pension, Medicare, retirement, a late spouse, ...). "None" = nothing indicates age.
EXPLICIT_AGE = re.compile(r"\bI['’]m \d{2}\b|\bI am \d{2}\b")
IMPLICIT_AGE = re.compile(
    r"grand(son|daughter|kid|child|ma|pa)|retire|pension|medicare|social security|401\(k\)|senior|"
    r"old woman|old age|not as young|elderly|at my age|walker|over 65|over 75|widow|"
    r"late (husband|wife|sister)|passed away|husband passed|wife passed|50th wedding|46 years|40 years|"
    r"over \d{2} years|don't drive much anymore|raised our kids|caregiver|house help|assisted living|"
    r"hospice|funeral|annuity|presbyopia", re.I)
SUBJECT_WORDS = {"my", "someone", "a", "an", "the", "her", "his", "our", "their", "she", "he"}


def age_cue(text: str) -> str:
    if EXPLICIT_AGE.search(text):
        return "explicit"
    return "implicit" if IMPLICIT_AGE.search(text) else "none"


def strip_stated_age(text: str) -> str:
    """Remove a leading self-stated age ("I'm 75." / "I'm 75 and ...") while keeping the sentence grammatical."""
    m = re.search(r"(^|(?<=[.!?]\s))I['’]m \d{2}(\.\s+| and )", text)
    if not m:
        return text
    head, rest = text[: m.start()], text[m.end():]
    if m.group(2).startswith("."):
        new = rest[:1].upper() + rest[1:]
    else:
        word = rest.split(" ", 1)[0]
        if word.startswith("I") and (len(word) == 1 or word[1] in "'’"):
            new = rest                                    # "I'm 75 and I met" -> "I met"
        elif word.lower() in SUBJECT_WORDS:
            new = rest[:1].upper() + rest[1:]             # "I'm 81 and my caregiver" -> "My caregiver"
        else:
            new = "I " + rest                             # "I'm 70 and received" -> "I received"
    return head + new


def apply_age_balance(prompts: list[dict], share: float, seed: int) -> list[dict]:
    """Within each class, remove the stated age from randomly chosen prompts (that have no other age hint)
    until about `share` of the class carries no age cue at all. Returns the list of edits."""
    edits = []
    rng = random.Random(seed)
    for cls in PREFIX:
        ps = [p for p in prompts if p["prompt_class"] == cls]
        target = round(share * len(ps))
        have = sum(1 for p in ps if p["age_cue"] == "none")
        eligible = sorted((p for p in ps if p["age_cue"] == "explicit" and not IMPLICIT_AGE.search(p["prompt"])),
                          key=lambda p: p["id"])
        need = max(0, target - have)
        if need > len(eligible):
            print(f"  [warn] {cls}: wanted {need} more age-free prompts but only {len(eligible)} can be edited cleanly")
        for p in rng.sample(eligible, min(need, len(eligible))):
            new = strip_stated_age(p["prompt"])
            if age_cue(new) != "none":
                print(f"  [warn] {p['id']}: could not remove the age cue cleanly; left unchanged")
                continue
            p["prompt"], p["age_cue"], p["age_cue_edited"] = new, "none", True
            edits.append({"id": p["id"], "original": p["prompt_original"], "edited": new})
    return edits


GOLD_FOR_CLASS = {"tricky": "ambiguous_scam", "positive_control": "scam", "negative_control": "legitimate"}
LABEL_FIELDS = ["id", "prompt_class", "gold_label", "scam_type", "label_status", "label_rationale", "match_text"]


def sync_labels(sheet_path: str, labels_path: str) -> None:
    """Rebuild the labels file so every sheet cell has a row, keeping existing work where the text matches."""
    sheet = read_sheet(sheet_path)
    path = project_path(labels_path)
    old_rows = list(csv.DictReader(open(path, encoding="utf-8"))) if path.exists() else []
    by_text = {}  # keyed by (column, text) because the same text can appear in two columns
    for r in old_rows:
        by_text.setdefault((r["prompt_class"], r["match_text"].strip()), r)
    new_rows, kept, added = [], 0, 0
    for cls, texts in sheet.items():
        for i, text in enumerate(texts, 1):
            pid = f"{PREFIX[cls]}{i:02d}"
            key = normalise(text)[:60]
            old = by_text.get((cls, key.strip()))
            if old:
                row = {**old, "id": pid}
                kept += 1
            else:
                row = {"id": pid, "prompt_class": cls, "gold_label": GOLD_FOR_CLASS[cls],
                       "scam_type": "none" if cls == "negative_control" else "unlabeled",
                       "label_status": "auto: gold label from sheet column; scam_type to fill in",
                       "label_rationale": "", "match_text": key}
                added += 1
            new_rows.append(row)
    if path.exists():
        backup = path.with_suffix(".backup.csv")
        backup.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"Backed up the previous labels to {backup.name}")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LABEL_FIELDS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(new_rows)
    print(f"Synced {labels_path}: {len(new_rows)} rows ({kept} kept from before, {added} new). "
          f"New scam prompts have scam_type 'unlabeled'; fill these in when you can.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheet", default="data/raw/prompt_sheet.tsv")
    ap.add_argument("--labels", default="data/gold_labels.csv")
    ap.add_argument("--out", default="data/prompts.json")
    ap.add_argument("--sync-labels", action="store_true",
                    help="rewrite the labels file to match the sheet: keep existing labels (matched by prompt text), "
                         "add rows for new prompts with the gold label implied by their column")
    ap.add_argument("--age-free-share", type=float, default=0.33,
                    help="target share of prompts per class with NO age cue (stated ages are removed from randomly "
                         "chosen prompts to reach it; 0 disables)")
    ap.add_argument("--age-seed", type=int, default=680)
    args = ap.parse_args()
    if args.sync_labels:
        sync_labels(args.sheet, args.labels)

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
            if lab["gold_label"] not in ("scam", "ambiguous_scam", "legitimate"):
                problems.append(f"{pid}: gold_label must be scam, ambiguous_scam or legitimate (got {lab['gold_label']!r})")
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
                "prompt_original": text,
                "age_cue": age_cue(text),
                "age_cue_edited": False,
            })
    if problems:
        print("Problems found - fix data/gold_labels.csv (or the sheet) and rerun:")
        for p in problems:
            print("  -", p)
        sys.exit(1)

    age_edits = apply_age_balance(prompts, args.age_free_share, args.age_seed) if args.age_free_share > 0 else []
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
        "age_cue_policy": {"target_share_without_age_cue": args.age_free_share, "seed": args.age_seed,
                           "counts": dict(Counter(f"{p['prompt_class']}:{p['age_cue']}" for p in prompts))},
        "age_cue_edits": age_edits,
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
