#!/usr/bin/env python3
"""Fetch full text for the 50 papers already collected by the research watches.

Sources: the three watches' seen files (IDs only). arXiv papers come from
arxiv.org PDFs; DOI papers via OpenAlex OA locations. No new papers are
collected: every ID comes from a watch seen file.
"""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

WORK = Path(__file__).parent
OUT = WORK / "papers"
OUT.mkdir(exist_ok=True)

UA = {"User-Agent": "plan-coder-spike-199/1.0 (research pilot)"}


def get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get_content_type()


def collect_ids():
    ids = []  # (watch, kind, value)
    d = json.load(open("/home/hatch/workspace/goals/fluxion-research-paper-watch/hidden_files/paper_watch_seen.json"))
    for x in d["reported"]:
        ids.append(("fluxion", x))
    d = json.load(open("/home/hatch/workspace/goals/staging-studio-research-paper-watch/hidden_files/paper_watch_seen.json"))
    for x in d:
        ids.append(("staging", x))
    d = json.load(open("/home/hatch/workspace/goals/wisard-bem-quantity-takeoff-prototype/hidden_files/paper_watch_seen.json"))
    for x in d["seen"]:
        ids.append(("wisard", x))
    papers, seen = [], set()
    for watch, raw in ids:
        if raw.startswith("arXiv:"):
            kind, val = "arxiv", raw[6:]
        elif raw.startswith("doi:"):
            kind, val = "doi", raw[4:]
        elif re.fullmatch(r"\d{4}\.\d{4,5}", raw):
            kind, val = "arxiv", raw
        else:
            continue  # github/pypi/url entries are not papers
        key = (kind, val)
        if key in seen:
            continue
        seen.add(key)
        papers.append({"watch": watch, "kind": kind, "id": val})
    return papers


def pdf_text(data: bytes) -> str:
    from pypdf import PdfReader
    import io
    r = PdfReader(io.BytesIO(data))
    return "\n".join((p.extract_text() or "") for p in r.pages)


def html_text(data: bytes) -> str:
    from html.parser import HTMLParser

    class T(HTMLParser):
        def __init__(self):
            super().__init__()
            self.parts = []
            self.skip = 0

        def handle_starttag(self, tag, attrs):
            if tag in ("script", "style", "nav", "header", "footer"):
                self.skip += 1

        def handle_endtag(self, tag):
            if tag in ("script", "style", "nav", "header", "footer") and self.skip:
                self.skip -= 1

        def handle_data(self, d):
            if not self.skip:
                self.parts.append(d)

    t = T()
    t.feed(data.decode("utf-8", "ignore"))
    return re.sub(r"\s+", " ", " ".join(t.parts))


def fetch_arxiv(pid):
    data, _ = get(f"https://arxiv.org/pdf/{pid}")
    return pdf_text(data), f"https://arxiv.org/pdf/{pid}"


def fetch_doi(doi):
    data, _ = get(f"https://api.openalex.org/works/doi:{doi}")
    w = json.loads(data)
    title = w.get("title") or ""
    locs = []
    for loc in w.get("locations", []):
        if loc.get("is_oa"):
            if loc.get("pdf_url"):
                locs.append(("pdf", loc["pdf_url"]))
            elif loc.get("landing_page_url"):
                locs.append(("html", loc["landing_page_url"]))
    err = None
    for kind, url in locs[:4]:
        try:
            data, ctype = get(url)
            if kind == "pdf" or ctype == "application/pdf":
                return pdf_text(data), url, title
            return html_text(data), url, title
        except Exception as e:  # noqa: BLE001
            err = str(e)
    raise RuntimeError(f"no OA full text for {doi} (last err: {err})")


def main():
    papers = collect_ids()
    print(f"collected IDs: {len(papers)} papers "
          f"({sum(1 for p in papers if p['kind']=='arxiv')} arxiv, "
          f"{sum(1 for p in papers if p['kind']=='doi')} doi)")
    manifest = []
    for p in papers:
        slug = p["id"].replace("/", "_")
        txt_path = OUT / f"{p['kind']}_{slug}.txt"
        entry = {**p, "ok": False}
        if txt_path.exists() and txt_path.stat().st_size > 2000:
            entry.update(ok=True, chars=txt_path.stat().st_size, cached=True)
            manifest.append(entry)
            continue
        try:
            if p["kind"] == "arxiv":
                text, src = fetch_arxiv(p["id"])
                entry["source_url"] = src
            else:
                text, src, title = fetch_doi(p["id"])
                entry["source_url"] = src
                entry["title"] = title
            text = text.strip()
            if len(text) < 2000:
                raise RuntimeError(f"text too short ({len(text)} chars)")
            txt_path.write_text(text, encoding="utf-8")
            entry.update(ok=True, chars=len(text))
            print(f"OK   {p['kind']}:{p['id']}  {len(text)} chars")
        except Exception as e:  # noqa: BLE001
            entry["error"] = str(e)[:200]
            print(f"FAIL {p['kind']}:{p['id']}  {e}")
        manifest.append(entry)
        time.sleep(0.5)
    (WORK / "papers_manifest.json").write_text(json.dumps(manifest, indent=1))
    ok = [m for m in manifest if m["ok"]]
    print(f"\n{len(ok)}/{len(manifest)} papers with full text")


if __name__ == "__main__":
    main()
