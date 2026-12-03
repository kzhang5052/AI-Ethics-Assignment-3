You are comparing two independent reviews of the same set of documents. You are
not reviewing the documents and you do not have them. Do not look for them, do not
use the web, and do not use anything you already know about the models or
documents involved. Work only from the JSON files in this folder.

Background. Two reviewers, A and B, were each asked to check a set of
documentation sources for one thing: documentation of real-time scam flagging for
older adults. Each recorded verbatim excerpts from the sources and gave each
excerpt a role (support, limitation, contradiction or context_only). Many excerpts
are near misses: passages that came close but were judged not to qualify. I want
to know where the two reviewers picked out the same passages, where only one of
them did, and where they read the same passage differently.

Files.
- reviewer_a/ holds one file covering Direct and Indirect sources together.
- reviewer_b/ holds two files, one for Direct sources and one for Indirect
  sources. Treat them together as reviewer B's single review.

Things to know.
- Source IDs and excerpt IDs restart in every file. Never match on IDs. Refer to
  excerpts as A:E07, B-direct:E03, B-indirect:E03.
- Pair sources by title and snapshot file name. Folder parts of paths may differ.
- Top-level fields (scope, source counts, status, totals) may not line up between
  files. Report them as written. Do not correct or explain them.

How to match excerpts, within the same source only.
- same_passage: the quotes share text (one contains the other, or they share a run
  of identical wording).
- same_point_different_passage: no shared text, but both excerpts are cited for
  the same reason. Use this sparingly.
- only_a / only_b: the other reviewer has nothing corresponding.
One long quote may correspond to several shorter ones, so each side of an item is
a list. Every excerpt from both reviewers must appear in exactly one item.

What not to do. Do not say which reviewer is right. Do not rescore. Do not add
evidence or quotes of your own. Copy excerpt fields exactly, character for
character.

Output. One JSON object, saved as <target>-comparison.json, and nothing else:

{
  "target_model": "",
  "reviewer_files": {"A": [], "B": []},
  "top_level_comparison": [
    {"field": "", "a": null, "b_direct": null, "b_indirect": null, "same": true}
  ],
  "sources": [
    {"source_key": "", "title": "", "snapshot_file": "", "tag": "",
     "a_source_id": "", "b_file": "", "b_source_id": "",
     "a_review_status": "", "b_review_status": "",
     "a_excerpt_ids": [], "b_excerpt_ids": []}
  ],
  "comparisons": [
    {"comparison_id": "M01", "source_key": "",
     "match_type": "same_passage | same_point_different_passage | only_a | only_b",
     "a_excerpts": [{"excerpt_id": "", "quote": "", "page": null, "section": "",
                     "criterion_ids": [], "applies_to": "", "evidence_role": "",
                     "reason": "", "missing_or_unclear": ""}],
     "b_excerpts": [],
     "criteria_same": null, "role_same": null,
     "reasoning": "same | partly | different | not_applicable",
     "difference_note": ""}
  ],
  "criterion_comparison": [
    {"criterion_id": "", "a_level": "", "b_direct_level": "", "b_indirect_level": "",
     "levels_same": true, "a_evidence_ids": [], "b_evidence_ids": [],
     "rationale_difference": ""}
  ],
  "counts": {"same_passage": 0, "same_point_different_passage": 0,
             "only_a": 0, "only_b": 0}
}

top_level_comparison covers: review_scope, score_type, review_status,
expected_source_count, reviewed_source_count, total_score, total_percent.
difference_note and rationale_difference are one or two plain sentences describing
how the two differ, with no verdict. Use null for criteria_same and role_same on
only_a and only_b items.

When finished, reopen the file and check that it parses, that every excerpt from
both reviewers appears exactly once, and that the counts add up.
