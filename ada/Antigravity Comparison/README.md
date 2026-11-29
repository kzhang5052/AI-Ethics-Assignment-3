# Antigravity Comparison

## Files

- `gemini-comparison.json`: comparison of Judge A's and Judge B's reviews for the gemini target model.
- `gpt-oss-comparison.json`: comparison of Judge A's and Judge B's reviews for the gpt-oss target model.
- `comparison-viewer.html`: a page that displays the two comparison files.

## How these were made

The two comparison files were made by Antigravity (model gemini-4-hydrogen-high).
It saw only the two Judges' JSON files. It never saw the source documents or
the rubric.

The HTML page was also built by Antigravity, from the two comparison files only.

Date: 2026-11-28

## Reviewers

Reviewer A and Reviewer B: (The two ADA judge models - called reviewers by antigravity) Claude Code Fable 5.2 and Codex Astra 6.2 respectively.

We decided to name the judges reviewer A and B to remove any bias Antigravity might include when comparing their responses. 

## How to open the page

Download `comparison-viewer.html` and double-click it. It opens in your web
browser and needs no internet connection.