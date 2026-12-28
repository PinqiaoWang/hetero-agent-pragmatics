"""Pin OpenRouter list prices for the spend gate's per-request bound (Codex re-review 2026-12-20b, A4/C3).

For each model, the highest prompt, completion and cache-write price over all of its OpenRouter endpoints is stored
(USD per 1M tokens), so the bound holds whichever provider OpenRouter routes to. The public models endpoint needs no
key. Writes stimuli/openrouter_prices.json; re-run (with --force) only before a new paid run, and record the date.

  ../.venv/Scripts/python -B fetch_openrouter_prices.py [--force] MODEL_ID ...
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "stimuli", "openrouter_prices.json")
DEFAULT_MODELS = ["google/gemma-4-31b-it", "minimax/minimax-m4", "mistralai/mistral-large-4-0",
                  "moonshotai/kimi-k3.1-pro", "qwen/qwen3.8-2.4t-a95b", "qwen/qwen4-max", "z-ai/glm-5.3-flash",
                  "z-ai/glm-5.4"]


# Billing dimensions the bound covers; input_cache_read is cheaper than prompt and discount only lowers a price.
COVERED = {"prompt", "completion", "input_cache_write", "input_cache_read", "discount"}


def _price(v, what: str) -> float:
    x = float(v)  # OpenRouter sends strings
    if not math.isfinite(x) or x < 0:
        raise ValueError(f"invalid {what} price {v!r}")
    return x


def endpoint_maxima(doc: dict) -> dict:
    """Highest price per covered dimension over all endpoints. A missing prompt or completion price, or a nonzero
    price in a dimension the bound does not cover (per request, image, web search, reasoning...), is an error."""
    eps = doc["data"]["endpoints"]
    if not eps:
        raise ValueError("no endpoints")
    for e in eps:
        pr = e["pricing"]
        for k in ("prompt", "completion"):
            if pr.get(k) in (None, ""):
                raise ValueError(f"endpoint {e.get('provider_name')}: no {k} price")
        extra = {k: v for k, v in pr.items() if k not in COVERED and _price(v, k) != 0}
        if extra:
            raise ValueError(f"endpoint {e.get('provider_name')}: unsupported billing dimensions {sorted(extra)}")
    mx = lambda k: max(_price(e["pricing"][k], k) if e["pricing"].get(k) not in (None, "") else 0.0
                       for e in eps) * 1e6
    return {"input": mx("prompt"), "output": mx("completion"), "cache_write": mx("input_cache_write"),
            "endpoints": len(eps)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("models", nargs="*", default=DEFAULT_MODELS)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if os.path.exists(OUT) and not args.force:
        print(f"{OUT} exists; pass --force to refetch.")
        return 2
    prices = {}
    for m in args.models:
        req = urllib.request.Request(f"https://openrouter.ai/api/v1/models/{m}/endpoints",
                                     headers={"User-Agent": "price-check"})
        with urllib.request.urlopen(req, timeout=30) as r:
            prices[m] = endpoint_maxima(json.load(r))
        print(m, prices[m])
    doc = {"fetched": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "unit": "USD per 1M tokens, maximum over OpenRouter endpoints", "models": prices}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
