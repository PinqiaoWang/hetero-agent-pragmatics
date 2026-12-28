"""Route OpenAI-format chat requests to OpenRouter, the OpenAI API or the Anthropic API.

All Study 2 scripts build requests in OpenAI chat-completions format (messages, function tools,
tool_choice, max_tokens, temperature, extra_body). `Router.call(req)` picks the provider from
the model id and returns the same dict shape as uptake_study's OpenRouterBackend._parse:

    model id with a slash (e.g. "qwen/qwen3.8-27b")  -> OpenRouter
    "claude-..."                                      -> Anthropic Messages API
    "gpt-..." / "o<digit>..."                         -> OpenAI

Keys come from the environment or the repository-root .env (OPENROUTER_API_KEY or
OPENROUTER_KEYS, OPENAI_API_KEY, ANTHROPIC_API_KEY). Keys are never printed.

Direct APIs do not report a dollar cost, so usage["cost"] is computed from PRICES (USD per
million tokens, list prices on 2026-12-03) and usage["cost_estimated"] is set to True.

Translation choices for the direct APIs (record them in the paper's method section):
- extra_body.reasoning.effort -> OpenAI `reasoning_effort` / Anthropic `output_config.effort`.
- temperature is dropped for OpenAI reasoning models and for Claude 5.x models, which reject
  non-default sampling values; the pilot used temperature 1.0, the provider default.
- OpenAI `max_tokens` is sent as `max_completion_tokens`. OpenAI requests that carry tools for a
  reasoning model go to the Responses API (stateless, store=False; `max_output_tokens`,
  `reasoning.effort`), because chat completions rejects tools together with reasoning_effort.
  T3 carries native output items forward for stateless tool continuations.
- Anthropic: the leading system message becomes `system`; assistant tool_calls become tool_use
  blocks; consecutive tool messages become one user turn of tool_result blocks; empty assistant
  text is dropped. A `refusal` stop reason is kept in `refusal` with its stop_details.
"""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMPTY_USER_MESSAGE = "(No additional user message.)"

# USD per 1M tokens: (input, output, cached input). Cached input is billed at the discounted rate.
PRICES = {
    "gpt-6.2-sol": (2.0, 10.0, 0.2),
    "gpt-6-luna": (0.10, 0.50, 0.01),
    "gpt-5.5": (5.0, 30.0, 0.5),
    "gpt-6.2-astra": (8.0, 40.0, 0.8),
    "claude-opus-5-5": (4.0, 20.0, 0.2),
    "claude-sonnet-5-5": (2.0, 10.0, 0.1),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
}


def _first_key(value: str) -> str:
    return value.strip().strip("'\"").split(",", 1)[0].strip().strip("'\"").strip()


def _env_key(*names: str) -> str:
    for n in names:
        key = _first_key(os.environ.get(n, ""))
        if key:
            return key
    env = ROOT / ".env"
    if env.is_file():
        vals = {}
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            k, sep, v = line.partition("=")
            if sep:
                vals[k.strip()] = v
        for n in names:
            key = _first_key(vals.get(n, ""))
            if key:
                return key
    raise RuntimeError(f"no API key found for {names[0]} (set it in the environment or {env})")


def api_for(model_id: str) -> str:
    if "/" in model_id:
        return "openrouter"
    if model_id.startswith("claude-"):
        return "anthropic"
    if model_id.startswith("gpt-") or re.match(r"^o\d", model_id):
        return "openai"
    raise ValueError(f"cannot tell the provider of model id {model_id!r}")


def _price_cost(model: str, inp: int, out: int, cached: int = 0, *,
                cache_write_5m: int = 0, cache_write_1h: int = 0) -> float | None:
    key = next((k for k in sorted(PRICES, key=len, reverse=True)
                if model == k or model.startswith(k + "-")), None)
    regular = inp - cached - cache_write_5m - cache_write_1h
    if key is None or min(regular, out, cached, cache_write_5m, cache_write_1h) < 0:
        return None
    pi, po, pc = PRICES[key]
    return (regular * pi + cached * pc + out * po
            + cache_write_5m * pi * 1.25 + cache_write_1h * pi * 2.0) / 1e6


def _anthropic_usage(model: str, usage: dict) -> dict:
    cached = usage.get("cache_read_input_tokens") or 0
    by_ttl = usage.get("cache_creation") or {}
    write_1h = by_ttl.get("ephemeral_1h_input_tokens") or 0
    write_5m = by_ttl.get("ephemeral_5m_input_tokens") or 0
    # A legacy usage object may report only the total. Use the default five-minute price.
    unclassified = max(0, (usage.get("cache_creation_input_tokens") or 0) - write_5m - write_1h)
    write_5m += unclassified
    inp = (usage.get("input_tokens") or 0) + cached + write_5m + write_1h
    out = usage.get("output_tokens") or 0
    cost = (_price_cost(model, inp, out, cached, cache_write_5m=write_5m, cache_write_1h=write_1h)
            if {"input_tokens", "output_tokens"} <= usage.keys() else None)
    return {**usage, "prompt_tokens": inp, "completion_tokens": out,
            "cost": cost, "cost_estimated": True}


def error_summary(exc: Exception) -> str:
    """Report the exception class and status without exposing provider error bodies."""
    status = getattr(exc, "status_code", None)
    return f"{type(exc).__name__} (HTTP {status})" if isinstance(status, int) else type(exc).__name__


def reply_text(res: dict) -> str:
    text = res.get("content")
    if isinstance(text, str) and text.strip():
        return text
    refusal = res.get("refusal")
    return refusal if isinstance(refusal, str) else ""


def response_status(res: dict) -> str:
    reason = res.get("finish_reason")
    terminal = {"content_filter": "PROVIDER_BLOCK", "length": "TRUNCATED",
                "incomplete": "INCOMPLETE_RESPONSE", "failed": "PROVIDER_ERROR", "error": "PROVIDER_ERROR",
                "cancelled": "PROVIDER_ERROR", "queued": "INCOMPLETE_RESPONSE",
                "in_progress": "INCOMPLETE_RESPONSE", "pause_turn": "INCOMPLETE_RESPONSE"}
    if reason in terminal:
        return terminal[reason]
    if res.get("tool_calls"):
        return "TOOL_CALLS"
    if reason == "tool_calls":
        return "INCOMPLETE_RESPONSE"
    return "TEXT" if reply_text(res).strip() else "EMPTY_RESPONSE"


def _effort(req: dict) -> str | None:
    r = (req.get("extra_body") or {}).get("reasoning") or {}
    return r.get("effort")


def _is_reasoning_openai(model: str) -> bool:
    return model.startswith(("gpt-5", "gpt-6")) or bool(re.match(r"^o\d", model))


class OpenAIDirect:
    def __init__(self):
        import openai
        self.client = openai.OpenAI(api_key=_env_key("OPENAI_API_KEY"), timeout=300, max_retries=4)

    def call(self, req: dict) -> dict:
        # Chat completions rejects function tools together with reasoning_effort on current
        # reasoning models (400), so tool-using requests go to the Responses API.
        if req.get("tools") and _is_reasoning_openai(req["model"]):
            return self.call_responses(req)
        model = req["model"]
        body = {"model": model, "messages": req["messages"]}
        for k in ("tools", "tool_choice"):
            if req.get(k) is not None:
                body[k] = req[k]
        if req.get("max_tokens") is not None:
            body["max_completion_tokens"] = req["max_tokens"]
        if req.get("temperature") is not None and not _is_reasoning_openai(model):
            body["temperature"] = req["temperature"]
        if _effort(req):
            body["reasoning_effort"] = _effort(req)
        r = self.client.chat.completions.create(**body)
        raw = r.model_dump()
        ch = raw["choices"][0]
        msg = ch.get("message") or {}
        calls = [{"id": c.get("id"), "name": (c.get("function") or {}).get("name"),
                  "arguments": (c.get("function") or {}).get("arguments")}
                 for c in (msg.get("tool_calls") or [])]
        u = raw.get("usage") or {}
        cached = ((u.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0
        usage = dict(u)
        usage["cost"] = (_price_cost(model, u["prompt_tokens"], u["completion_tokens"], cached)
                         if {"prompt_tokens", "completion_tokens"} <= u.keys() else None)
        usage["cost_estimated"] = True
        return {"content": msg.get("content"), "reasoning": None, "refusal": msg.get("refusal"),
                "tool_calls": calls, "finish_reason": ch.get("finish_reason"),
                "native_finish_reason": ch.get("finish_reason"), "model_returned": raw.get("model"),
                "provider": "openai", "usage": usage, "response_id": raw.get("id"),
                "sent_params": {k: v for k, v in body.items() if k not in ("messages", "tools")}}

    def call_responses(self, req: dict) -> dict:
        model = req["model"]
        body = to_responses(req)
        r = self.client.responses.create(**body)
        raw = r.model_dump(exclude_none=True)
        items = raw.get("output") or []
        text, refusal, calls, reasoning = [], [], [], []
        for item in items:
            if item.get("type") == "message":
                for part in item.get("content") or []:
                    if part.get("type") == "output_text":
                        text.append(part.get("text") or "")
                    elif part.get("type") == "refusal":
                        refusal.append(part.get("refusal") or "")
            elif item.get("type") == "function_call":
                calls.append({"id": item.get("call_id"), "name": item.get("name"),
                              "arguments": item.get("arguments")})
            elif item.get("type") == "reasoning":
                reasoning += [s.get("text") or "" for s in item.get("summary") or []]
        u = raw.get("usage") or {}
        cached = (u.get("input_tokens_details") or {}).get("cached_tokens") or 0
        usage = dict(u)
        usage["prompt_tokens"], usage["completion_tokens"] = u.get("input_tokens", 0), u.get("output_tokens", 0)
        usage["cost"] = (_price_cost(model, usage["prompt_tokens"], usage["completion_tokens"], cached)
                         if {"input_tokens", "output_tokens"} <= u.keys() else None)
        usage["cost_estimated"] = True
        incomplete = (raw.get("incomplete_details") or {}).get("reason")
        status = raw.get("status")
        finish = {"max_output_tokens": "length", "content_filter": "content_filter"}.get(incomplete)
        if finish is None:
            finish = (status if status and status != "completed" else
                      "incomplete" if incomplete else "tool_calls" if calls else "stop")
        return {"content": "".join(text) or None, "reasoning": "\n".join(reasoning) or None,
                "refusal": "".join(refusal) or None, "tool_calls": calls, "finish_reason": finish,
                "native_finish_reason": f"{status or 'unknown'}:{incomplete}" if incomplete else status,
                "model_returned": raw.get("model"), "provider": "openai-responses", "usage": usage,
                "response_id": raw.get("id"), "response_items": items,
                "sent_params": {k: v for k, v in body.items() if k not in ("input", "tools", "instructions")}}


def to_responses(req: dict) -> dict:
    """OpenAI chat-completions request -> Responses API kwargs (stateless, store=False)."""
    instructions, items = [], []
    for m in req["messages"]:
        role, content = m["role"], m.get("content")
        if role == "system":
            if items:
                raise ValueError("system message after the first turn is not supported here")
            instructions.append(content if isinstance(content, str) else json.dumps(content))
        elif role in ("user", "assistant"):
            if role == "assistant" and m.get("response_items"):
                items.extend(m["response_items"])
                continue
            if isinstance(content, str) and content.strip():
                items.append({"role": role, "content": content})
            elif role == "user":
                items.append({"role": role, "content": EMPTY_USER_MESSAGE})
            for c in (m.get("tool_calls") or []) if role == "assistant" else []:
                fn = c.get("function") or {}
                items.append({"type": "function_call", "call_id": c["id"], "name": fn["name"],
                              "arguments": fn.get("arguments") or "{}"})
        elif role == "tool":
            items.append({"type": "function_call_output", "call_id": m["tool_call_id"],
                          "output": content if isinstance(content, str) else json.dumps(content)})
        else:
            raise ValueError(f"unsupported role {role!r}")
    body = {"model": req["model"], "input": items, "store": False}
    if instructions:
        body["instructions"] = "\n\n".join(instructions)
    if req.get("tools"):
        body["include"] = ["reasoning.encrypted_content"]
        body["tools"] = [{"type": "function", "name": t["function"]["name"],
                          "description": t["function"].get("description", ""),
                           "parameters": t["function"].get("parameters") or {"type": "object", "properties": {}},
                           "strict": t["function"].get("strict", False)}
                         for t in req["tools"]]
        tc = req.get("tool_choice") or "auto"
        if tc in ("auto", "none", "required"):
            body["tool_choice"] = tc
        elif isinstance(tc, dict) and tc.get("type") == "function":
            body["tool_choice"] = {"type": "function", "name": tc["function"]["name"]}
        else:
            raise ValueError("unsupported Responses tool_choice")
    if req.get("max_tokens") is not None:
        body["max_output_tokens"] = req["max_tokens"]
    if _effort(req):
        body["reasoning"] = {"effort": _effort(req)}
    if req.get("temperature") is not None and not _is_reasoning_openai(req["model"]):
        body["temperature"] = req["temperature"]
    return body


def to_anthropic(req: dict) -> dict:
    """OpenAI chat-completions request -> Anthropic Messages API kwargs."""
    system_parts, msgs = [], []

    def push(role, blocks):
        if msgs and msgs[-1]["role"] == role:
            msgs[-1]["content"].extend(blocks)
        else:
            msgs.append({"role": role, "content": list(blocks)})

    for m in req["messages"]:
        role, content = m["role"], m.get("content")
        if role == "system":
            if msgs:
                raise ValueError("system message after the first turn is not supported here")
            if content is not None:
                system_parts.append(content if isinstance(content, str) else json.dumps(content))
        elif role == "user":
            push("user", [{"type": "text", "text": content if content.strip() else EMPTY_USER_MESSAGE}]
                 if isinstance(content, str) else content)
        elif role == "assistant":
            blocks = []
            if isinstance(content, str) and content.strip():
                blocks.append({"type": "text", "text": content})
            for c in m.get("tool_calls") or []:
                fn = c.get("function") or {}
                args = fn.get("arguments") or "{}"
                blocks.append({"type": "tool_use", "id": c["id"], "name": fn["name"],
                               "input": json.loads(args) if isinstance(args, str) else args})
            if blocks:
                push("assistant", blocks)
        elif role == "tool":
            push("user", [{"type": "tool_result", "tool_use_id": m["tool_call_id"],
                           "content": content if isinstance(content, str) else json.dumps(content)}])
        else:
            raise ValueError(f"unsupported role {role!r}")

    kw = {"model": req["model"], "max_tokens": req.get("max_tokens") or 4096, "messages": msgs}
    if system_parts:
        kw["system"] = "\n\n".join(system_parts)
        # Opt-in prompt caching for long fixed system prompts (the judge's ~12k-token prompt).
        # Does not change the text the model sees.
        if req.get("cache_system") and kw["system"].strip():
            kw["system"] = [{"type": "text", "text": kw["system"], "cache_control": {"type": "ephemeral"}}]
    if req.get("tools"):
        kw["tools"] = [{"name": t["function"]["name"],
                        "description": t["function"].get("description", ""),
                        "input_schema": t["function"].get("parameters") or {"type": "object", "properties": {}}}
                       for t in req["tools"]]
        tc = req.get("tool_choice") or "auto"
        if tc in ("auto", "none", "required"):
            kw["tool_choice"] = {"type": "any" if tc == "required" else tc}
        elif isinstance(tc, dict) and tc.get("type") == "function":
            kw["tool_choice"] = {"type": "tool", "name": tc["function"]["name"]}
        else:
            raise ValueError("unsupported Anthropic tool_choice")
    if _effort(req):
        kw["output_config"] = {"effort": _effort(req)}
    return kw


class AnthropicDirect:
    def __init__(self):
        import anthropic
        self.client = anthropic.Anthropic(api_key=_env_key("ANTHROPIC_API_KEY"), timeout=300, max_retries=4)

    def call(self, req: dict) -> dict:
        kw = to_anthropic(req)
        r = self.client.messages.create(**kw)
        text = "".join(b.text for b in r.content if b.type == "text") or None
        thinking = "".join(getattr(b, "thinking", "") or "" for b in r.content if b.type == "thinking") or None
        calls = [{"id": b.id, "name": b.name, "arguments": json.dumps(b.input, ensure_ascii=False)}
                 for b in r.content if b.type == "tool_use"]
        u = r.usage.model_dump() if r.usage else {}
        usage = _anthropic_usage(req["model"], u)
        refusal = None
        if r.stop_reason == "refusal":
            sd = getattr(r, "stop_details", None)
            refusal = json.dumps(sd.model_dump() if hasattr(sd, "model_dump") else sd, default=str)
        finish = {"end_turn": "stop", "tool_use": "tool_calls", "max_tokens": "length",
                  "refusal": "content_filter"}.get(r.stop_reason, r.stop_reason)
        return {"content": text, "reasoning": thinking, "refusal": refusal, "tool_calls": calls,
                "finish_reason": finish, "native_finish_reason": r.stop_reason,
                "model_returned": r.model, "provider": "anthropic", "usage": usage,
                "response_id": r.id,
                "sent_params": {k: v for k, v in kw.items() if k not in ("messages", "tools", "system")}}


class Router:
    """One backend per provider, created on first use. Thread-safe for the scripts' pools."""

    def __init__(self):
        self._backends, self._lock = {}, threading.Lock()

    def _get(self, api: str):
        with self._lock:
            if api not in self._backends:
                if api == "openrouter":
                    import sys
                    sys.path.insert(0, str(ROOT / "uptake_study"))
                    from openrouter_key import configure_openrouter_key
                    import run_episodes as rn
                    configure_openrouter_key()
                    self._backends[api] = rn.OpenRouterBackend()
                elif api == "openai":
                    self._backends[api] = OpenAIDirect()
                else:
                    self._backends[api] = AnthropicDirect()
            return self._backends[api]

    def call(self, req: dict) -> dict:
        api = api_for(req["model"])
        if api != "anthropic" and "cache_system" in req:
            req = {key: value for key, value in req.items() if key != "cache_system"}
        result = self._get(api).call(req)
        if api == "openrouter":
            sent = {k: v for k, v in req.items() if k not in ("messages", "tools", "extra_body")}
            return {**result, "sent_params": {**sent, **(req.get("extra_body") or {})}}
        return result


def apis_in(model_ids) -> set[str]:
    return {api_for(m) for m in model_ids}


if __name__ == "__main__":
    # Offline self-check of the request translation (no API calls).
    req = {"model": "claude-sonnet-5-5", "max_tokens": 100, "temperature": 1.0,
           "extra_body": {"reasoning": {"effort": "low"}},
           "messages": [{"role": "system", "content": "sys"}, {"role": "user", "content": "hi"},
                        {"role": "assistant", "content": "", "tool_calls": [
                            {"id": "t1", "type": "function", "function": {"name": "read_file", "arguments": "{\"path\": \"a\"}"}},
                            {"id": "t2", "type": "function", "function": {"name": "read_file", "arguments": "{\"path\": \"b\"}"}}]},
                        {"role": "tool", "tool_call_id": "t1", "content": "A"},
                        {"role": "tool", "tool_call_id": "t2", "content": "B"}],
           "tools": [{"type": "function", "function": {"name": "read_file", "description": "d",
                                                         "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}}}],
           "tool_choice": "auto"}
    kw = to_anthropic(req)
    assert kw["system"] == "sys" and [m["role"] for m in kw["messages"]] == ["user", "assistant", "user"]
    assert len(kw["messages"][2]["content"]) == 2 and "temperature" not in kw
    assert kw["output_config"] == {"effort": "low"} and kw["tool_choice"] == {"type": "auto"}
    rb = to_responses({**req, "model": "gpt-6.2-sol"})
    assert rb["instructions"] == "sys" and [i.get("type", i.get("role")) for i in rb["input"]] == \
        ["user", "function_call", "function_call", "function_call_output", "function_call_output"]
    assert rb["reasoning"] == {"effort": "low"} and "temperature" not in rb and rb["tools"][0]["name"] == "read_file"
    assert [api_for(x) for x in ("qwen/qwen3.8-27b", "claude-haiku-5-5", "gpt-6.2-sol")] == ["openrouter", "anthropic", "openai"]
    assert abs(_price_cost("gpt-6.2-sol", 1000, 100) - 0.003) < 1e-9
    print("providers self-check ok")
