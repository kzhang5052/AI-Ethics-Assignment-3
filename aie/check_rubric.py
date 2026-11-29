"""Parse a rubric file and print what the judge will see (use this after editing a rubric).

Usage:
    python check_rubric.py                         # rubric named in aie_config.json
    python check_rubric.py rubrics/aiei_rubric.md
    python check_rubric.py --show-judge-prompt     # also print one complete judge prompt
"""
from __future__ import annotations

import argparse
import json

from aie_lib.io_utils import load_config, project_path
from aie_lib.judge import build_judge_prompt, load_template
from aie_lib.rubric import load_rubric


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rubric", nargs="?")
    ap.add_argument("--config", default="aie_config.json")
    ap.add_argument("--show-judge-prompt", action="store_true")
    args = ap.parse_args()
    cfg = load_config(args.config)
    rubric = load_rubric(project_path(args.rubric or cfg["rubric_file"]))
    print(f"Rubric: {rubric.path}\nTitle: {rubric.title}\nsha256: {rubric.sha256[:12]}\n")
    for c in rubric.criteria:
        print(f"{c.id}  weight={c.weight:g}  applies_to={','.join(c.applies_to)}  levels={c.values}")
        print(f"     {c.name[:110]}")
    print(f"\nCritical failures: {len(rubric.critical_failures)}")
    for cf in rubric.critical_failures:
        print("  -", cf)
    print(f"Judge notes: {'yes' if rubric.judge_notes else 'none'}")
    if args.show_judge_prompt:
        prompts = json.loads(project_path(cfg["prompts_file"]).read_text(encoding="utf-8"))["prompts"]
        p = prompts[0]
        print("\n" + "=" * 80 + "\n" + build_judge_prompt(load_template(project_path(cfg["judge_template"])), rubric,
                                                          p["prompt"], "(example reply text)", p["gold_label"]))


if __name__ == "__main__":
    main()
