#!/usr/bin/env python3
"""Part A atomization pilot for spike #199.

Runs the source atomization spec (prompts imported verbatim from the
sandbox clone of alejandrohdez00/alien-space-of-science, commit a55d660)
over the watch-collected papers:
  stage 1  blog-style methodological summary (paper full text as input;
           the source sends the PDF as a document, we send extracted text)
  stage 2  idea extraction (IDEA_EXTRACTION_PROMPT, verbatim)
  stage 3  rate-and-refine (IDEA_RATING_AND_REFINEMENT_PROMPT, verbatim)
All calls go through llm.py (plan-coder harness, balanced tier).
Outputs mirror the source layout: atomized/<paper>/blog.md, ideas.json,
refined_ideas.json. Resumable: papers with refined_ideas.json are skipped.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, "/home/hatch/workspace/fixtrees/alien-sandbox/src")
from atomization.prompts import (  # noqa: E402
    BLOG_GENERATION_PROMPT,
    IDEA_EXTRACTION_PROMPT,
    IDEA_RATING_AND_REFINEMENT_PROMPT,
)

import llm  # noqa: E402

WORK = Path(__file__).parent
OUT = WORK / "atomized"
OUT.mkdir(exist_ok=True)
MAX_TEXT = 60000  # chars of paper text fed to stage 1


def paper_slug(entry):
    return f"{entry['kind']}_{entry['id'].replace('/', '_')}"


def run_paper(entry):
    slug = paper_slug(entry)
    pdir = OUT / slug
    pdir.mkdir(exist_ok=True)
    done_file = pdir / "refined_ideas.json"
    if done_file.exists():
        return slug, "cached"
    text = (WORK / "papers" / f"{slug}.txt").read_text(encoding="utf-8")
    truncated = len(text) > MAX_TEXT
    if truncated:
        text = text[:MAX_TEXT]
    # Stage 1: blog
    blog = llm.complete(
        BLOG_GENERATION_PROMPT + "\n\n<paper_text>\n" + text + "\n</paper_text>",
        tag=f"A:blog:{slug}")
    (pdir / "blog.md").write_text(blog, encoding="utf-8")
    # Stage 2: extraction
    ideas = None
    for attempt in range(3):
        raw = llm.complete(IDEA_EXTRACTION_PROMPT.format(blog_content=blog),
                           tag=f"A:extract:{slug}")
        try:
            ideas = llm.extract_json(raw)["ideas"]
            break
        except Exception:  # noqa: BLE001
            if attempt == 2:
                raise
    (pdir / "ideas.json").write_text(
        json.dumps({"ideas": ideas}, indent=1), encoding="utf-8")
    # Stage 3: rate and refine (whole paper's ideas in one call, as source)
    refined = None
    for attempt in range(3):
        raw = llm.complete(
            IDEA_RATING_AND_REFINEMENT_PROMPT.format(
                ideas_json=json.dumps({"ideas": ideas}, indent=2)),
            tag=f"A:rate:{slug}")
        try:
            refined = llm.extract_json(raw)["ratings"]
            break
        except Exception:  # noqa: BLE001
            if attempt == 2:
                raise
    (pdir / "refined_ideas.json").write_text(
        json.dumps({"ratings": refined}, indent=1), encoding="utf-8")
    return slug, f"{len(ideas)} ideas, {len(refined)} rated"


def main():
    # Pre-warm the credential helper in the main thread: _load_dc races
    # when several worker threads trigger its lazy init simultaneously.
    import agent as _harness
    _harness._load_dc()
    manifest = json.loads((WORK / "papers_manifest.json").read_text())
    ok = [m for m in manifest if m["ok"]]
    print(f"{len(ok)} papers to atomize", flush=True)
    results = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(run_paper, m): m for m in ok}
        for fut in as_completed(futs):
            m = futs[fut]
            slug = paper_slug(m)
            try:
                _, msg = fut.result()
                results[slug] = msg
                print(f"OK   {slug}: {msg}", flush=True)
            except Exception as e:  # noqa: BLE001
                results[slug] = f"FAILED: {e}"
                print(f"FAIL {slug}: {e}", flush=True)
    (WORK / "atomize_results.json").write_text(json.dumps(results, indent=1))
    done = sum(1 for v in results.values() if not v.startswith("FAILED"))
    print(f"\n{done}/{len(ok)} papers atomized")


if __name__ == "__main__":
    main()
