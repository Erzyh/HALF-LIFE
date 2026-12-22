# -*- coding: utf-8 -*-
"""Instrument-use case studies: shared call runner.

Each request: {"id": str, "model": str, "body": {...}, "meta": {...}}. The vendor follows from the model id:
claude-* -> Anthropic Messages API through the official SDK (raw response body archived); everything else ->
the project's OpenAI-compatible client (halflife/harness/openai_client.py; OpenAI and Google endpoints).
Every call is appended to <run_dir>/calls.jsonl with the request body, the raw response JSON, HTTP status,
latency, timestamp and tracked cost. Resumable: ids already answered with status 200 are skipped.
A run stops submitting new calls once its tracked cost reaches cap_usd. No server-side fallback model is
requested on purpose: an answer from another model would not be a measurement of the model named in the request.
"""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "halflife" / "harness"))
from openai_client import OpenAIClient, load_env  # noqa: E402

PRICING = json.loads((ROOT / "halflife/data/instrument_use/pricing.json").read_text(encoding="utf-8"))["usd_per_1m"]
_oa = None
_an = None
_lock = threading.Lock()


def price(model):
    for k in sorted(PRICING, key=len, reverse=True):
        if model == k or model.startswith(k):
            return PRICING[k]
    raise KeyError(f"no price for {model}")


def cost(model, usage):
    p = price(model)
    u = usage or {}
    if model.startswith("claude"):
        return (u.get("input_tokens", 0) * p["input"] + u.get("cache_creation_input_tokens", 0) * p["input"] * 1.25
                + u.get("cache_read_input_tokens", 0) * p["cached"] + u.get("output_tokens", 0) * p["output"]) / 1e6
    pt = u.get("prompt_tokens", 0)
    cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0
    out = max(u.get("completion_tokens", 0), u.get("total_tokens", 0) - pt)   # Gemini reports thinking only in the total
    return ((pt - cached) * p["input"] + cached * p["cached"] + out * p["output"]) / 1e6


def call(model, body):
    """-> (response dict, latency ms, http status)."""
    global _oa, _an
    t = time.time()
    if model.startswith("claude"):
        import anthropic
        with _lock:
            if _an is None:
                _an = anthropic.Anthropic(api_key=load_env().get("ANTHROPIC_API_KEY"), max_retries=4, timeout=600)
        try:
            raw = _an.messages.with_raw_response.create(**body)
            return json.loads(raw.text), int((time.time() - t) * 1000), raw.status_code
        except anthropic.APIStatusError as e:
            try:
                return e.response.json(), int((time.time() - t) * 1000), e.status_code
            except Exception:
                return {"error": str(e)[:500]}, int((time.time() - t) * 1000), e.status_code
        except anthropic.APIConnectionError as e:
            return {"error": repr(e)[:500]}, int((time.time() - t) * 1000), 0
    with _lock:
        if _oa is None:
            _oa = OpenAIClient()
    return _oa.chat(body)


def text_of(model, resp):
    if model.startswith("claude"):
        return "".join(b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text")
    ch = (resp.get("choices") or [{}])[0]
    return ((ch.get("message") or {}).get("content")) or ""


def load(run_dir):
    out = {}
    p = Path(run_dir) / "calls.jsonl"
    if p.exists():
        for line in open(p, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                if r["status"] == 200:
                    out[r["id"]] = r
    return out


def run(requests, run_dir, cap_usd, workers=4, label=""):
    run_dir = Path(run_dir); run_dir.mkdir(parents=True, exist_ok=True)
    done = load(run_dir)
    spent = sum(r.get("cost_usd", 0) for r in done.values())
    todo = [r for r in requests if r["id"] not in done]
    state = {"spent": spent, "n": 0, "err": 0, "stop": False}
    fh = open(run_dir / "calls.jsonl", "a", encoding="utf-8")

    def one(req):
        if state["stop"]:
            return
        resp, ms, status = call(req["model"], req["body"])
        usage = resp.get("usage") if isinstance(resp, dict) else None
        c = cost(req["model"], usage) if status == 200 else 0.0
        rec = {"id": req["id"], "model": req["model"], "meta": req.get("meta"), "request": req["body"], "response": resp,
               "status": status, "latency_ms": ms, "ts": datetime.now(timezone.utc).isoformat(), "cost_usd": round(c, 6)}
        with _lock:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush()
            state["spent"] += c; state["n"] += 1; state["err"] += status != 200
            if state["spent"] >= cap_usd:
                state["stop"] = True
            if state["n"] % 25 == 0:
                print(f"  {label}: {state['n']}/{len(todo)} calls, ${state['spent']:.3f}, errors {state['err']}", flush=True)

    with ThreadPoolExecutor(workers) as ex:
        for f in as_completed([ex.submit(one, r) for r in todo]):
            f.result()
    fh.close()
    print(f"{label}: {state['n']} new calls ({len(done)} already there), tracked ${state['spent']:.3f}, errors {state['err']}"
          + (" -- STOPPED AT CAP" if state["stop"] else ""), flush=True)
    return load(run_dir)
