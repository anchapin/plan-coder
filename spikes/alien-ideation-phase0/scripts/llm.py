#!/usr/bin/env python3
"""Thin completion driver over the plan-coder harness provider layer.

Imports agent.py from the plan-coder skill bin/ and uses its chat() with a
(minimax, zai) chain at a chosen tier. Tracks cumulative token usage.
Used for every LLM call in spike #199 Phase 0 (atomization, judging,
baseline ideation, reconstruction). No tools are offered to the models:
these are single-shot completions with the source prompts.
"""
import json
import sys
import threading
from pathlib import Path

sys.path.insert(0, "/home/hatch/workspace/skills/plan-coder/bin")
sys.path.append("/home/hatch/workspace/plan-coder-repo/bin")  # codemap, plans

import agent as harness  # noqa: E402

_lock = threading.Lock()
USAGE = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "by": {}}
USAGE_FILE = Path(__file__).parent / "usage.jsonl"


def make_chain(tier="balanced", providers=("minimax", "zai")):
    chain = []
    for pname in providers:
        p = harness.PROVIDERS[pname]
        tiers = p.get("tiers", {})
        chain.append((pname, p, tiers.get(tier, p["default_model"])))
    return chain


CHAINS = {
    ("balanced", ("minimax", "zai")): make_chain("balanced"),
    ("flagship", ("minimax", "zai")): make_chain("flagship"),
    ("flagship", ("zai", "minimax")): make_chain("flagship", ("zai", "minimax")),
    ("balanced", ("zai", "minimax")): make_chain("balanced", ("zai", "minimax")),
}


def complete(prompt, tier="balanced", providers=("minimax", "zai"),
             system=None, tag=""):
    chain = CHAINS[(tier, providers)]
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    data, name, model = harness.chat(chain, messages, [])
    msg = data["choices"][0]["message"]
    text = msg.get("content") or ""
    usage = data.get("usage") or {}
    rec = {
        "tag": tag, "provider": name, "model": model,
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
    }
    with _lock:
        USAGE["calls"] += 1
        USAGE["prompt_tokens"] += rec["prompt_tokens"]
        USAGE["completion_tokens"] += rec["completion_tokens"]
        key = f"{name}/{model}"
        b = USAGE["by"].setdefault(key, {"calls": 0, "prompt_tokens": 0,
                                         "completion_tokens": 0})
        b["calls"] += 1
        b["prompt_tokens"] += rec["prompt_tokens"]
        b["completion_tokens"] += rec["completion_tokens"]
        with open(USAGE_FILE, "a") as f:
            f.write(json.dumps(rec) + "\n")
    return text


def extract_json(text):
    """Parse JSON from an LLM response, tolerating code fences/prose."""
    import re
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    if t.startswith("```"):
        t = t.split("```", 2)[1]
        if t.startswith("json"):
            t = t[4:]
        t = t.rsplit("```", 1)[0]
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        start = min([i for i in (t.find("{"), t.find("[")) if i >= 0],
                    default=-1)
        if start < 0:
            raise
        # find matching close by trial
        for end in range(len(t), start, -1):
            try:
                return json.loads(t[start:end])
            except json.JSONDecodeError:
                continue
        raise


if __name__ == "__main__":
    out = complete("Reply with exactly the word: smoke", tag="smoke")
    print("RESPONSE:", out[:100])
    print("USAGE:", json.dumps(USAGE, indent=1))
