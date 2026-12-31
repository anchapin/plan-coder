#!/usr/bin/env python3
"""Recovery pass for failed paper fetches (spike #199 Part A corpus)."""
import json
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fetch_papers import get, pdf_text, html_text  # noqa: E402

WORK = Path(__file__).parent
OUT = WORK / "papers"


def save(kind, pid, text):
    text = text.strip()
    if len(text) < 2000:
        raise RuntimeError(f"too short ({len(text)})")
    path = OUT / f"{kind}_{pid.replace('/', '_')}.txt"
    path.write_text(text, encoding="utf-8", errors="replace")
    print(f"OK {kind}:{pid} {len(text)} chars -> {path.name}")
    return {"watch": "recovered", "kind": kind, "id": pid, "ok": True,
            "chars": len(text)}


results = []

# 1. arXiv 2610.29257: encoding bug in the first pass
try:
    data, _ = get("https://arxiv.org/pdf/2610.29257")
    results.append(save("arxiv", "2610.29257", pdf_text(data)))
except Exception as e:  # noqa: BLE001
    print("FAIL arxiv 2610.29257:", e)

# 2. arXiv 2611.37262: check the API, try alternate hosts
try:
    data, _ = get("http://export.arxiv.org/api/query?id_list=2611.37262")
    print("arxiv api says:", b"<entry>" in data, len(data))
    data, _ = get("https://export.arxiv.org/pdf/2611.37262")
    results.append(save("arxiv", "2611.37262", pdf_text(data)))
except Exception as e:  # noqa: BLE001
    print("FAIL arxiv 2611.37262:", e)

# 3. MDPI Energies paper via its canonical article URL
try:
    data, _ = get("https://www.mdpi.com/1996-1073/16/18/9131")
    results.append(save("doi", "10.3390/en16189131", html_text(data)))
except Exception as e:  # noqa: BLE001
    print("FAIL mdpi en16189131:", e)

# 4. Springer Building Simulation article page (may be OA)
try:
    data, _ = get("https://link.springer.com/article/10.1007/s12273-026-1501-5")
    results.append(save("doi", "10.1007/s12273-026-1501-5", html_text(data)))
except Exception as e:  # noqa: BLE001
    print("FAIL springer s12273:", e)

# 5. Follow the DOI redirect for 10.63044/s26akh004 and fetch the landing page
try:
    req = urllib.request.Request("https://doi.org/10.63044/s26akh004",
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        final_url = r.geturl()
        ctype = r.headers.get_content_type()
        data = r.read()
    print("s26akh004 resolved to", final_url, ctype)
    text = pdf_text(data) if ctype == "application/pdf" else html_text(data)
    results.append(save("doi", "10.63044/s26akh004", text))
except Exception as e:  # noqa: BLE001
    print("FAIL s26akh004:", e)

# 6. SSRN delivery endpoint
try:
    data, ctype = get("https://papers.ssrn.com/sol3/Delivery.cfm?abstractid=7656125")
    text = pdf_text(data) if ctype == "application/pdf" else html_text(data)
    results.append(save("doi", "10.2139/ssrn.7656125", text))
except Exception as e:  # noqa: BLE001
    print("FAIL ssrn:", e)

manifest = json.loads((WORK / "papers_manifest.json").read_text())
fixed = {(r["kind"], r["id"]) for r in results}
for m in manifest:
    if (m["kind"], m["id"]) in fixed:
        m["ok"] = True
        m.pop("error", None)
        m["recovered"] = True
(WORK / "papers_manifest.json").write_text(json.dumps(manifest, indent=1))
print("total OK now:", sum(1 for m in manifest if m["ok"]))
