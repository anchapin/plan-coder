#!/usr/bin/env python3
"""Single-turn model access for the #210 spike, through the plan-coder
harness's own provider chain.

Imports bin/agent.py from the live plan-coder skill and uses its chat()
failover chain (provider minimax,zai, model tier balanced, i.e.
MiniMax-M2.7 with z.ai GLM failover) and its credential handling. No
agent loop, no tools: the editor and scorer in this spike are single-turn
classifiers/generators, so the harness's chat layer is the practical
route. Every call is appended to results/token_ledger.jsonl.
"""
import importlib.util
import json
import sys
import threading
from pathlib import Path

AGENT = Path("/home/hatch/workspace/skills/plan-coder/bin/agent.py")
SPIKE = Path(__file__).resolve().parent.parent
LEDGER = SPIKE / "results" / "token_ledger.jsonl"
_lock = threading.Lock()

spec = importlib.util.spec_from_file_location("plan_coder_agent", AGENT)
mod = importlib.util.module_from_spec(spec)
sys.path.insert(0, str(AGENT.parent))
# agent.py imports codemap/plans, which live in the repo clone's bin/.
sys.path.insert(0, "/home/hatch/workspace/plan-coder-repo/bin")
spec.loader.exec_module(mod)

CHAIN = [
    (name, mod.PROVIDERS[name], mod.PROVIDERS[name]["tiers"]["balanced"])
    for name in ("minimax", "zai")
]

# Warm the credential-helper cache in the main thread: agent.py's
# _load_dc() is not thread-safe on first use (a racing thread can cache
# None), and the scorer runs calls concurrently.
mod._load_dc()


def call(messages, role):
    data, provider, model = mod.chat(CHAIN, messages, [])
    usage = data.get("usage") or {}
    text = ""
    try:
        text = data["choices"][0]["message"].get("content") or ""
    except Exception:
        text = ""
    row = {
        "role": role,
        "provider": provider,
        "model": model,
        "tokens_in": usage.get("prompt_tokens", 0),
        "tokens_out": usage.get("completion_tokens", 0),
    }
    with _lock:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with LEDGER.open("a") as fh:
            fh.write(json.dumps(row) + "\n")
    return text, row
