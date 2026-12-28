"""Hard budget cap with a per-request maximum charge, durable admissions and a single-owner ledger (Codex reviews
2026-12-20 A4/A5, 2026-12-20b A4/A5/C3, 2026-12-20c S1-S4). Used by run_t3_matrix.py, run_t3_state.py,
run_bench_elicit.py and run_bench_judge.py.

Bound. Before dispatch each request gets a maximum charge, `request_bound(req)`:

    bound = (input_tokens_max * input_price_max + max_tokens * output_price_max) / 1e6

- input_tokens_max = UTF-8 bytes of the serialized request + OVERHEAD_TOKENS (4,000: chat template and tool-use
  system tokens the provider adds). Byte-level tokenizers never produce more tokens than bytes.
- input_price_max = max(INPUT_MULT x list input price, cache-write price), INPUT_MULT = 2 (long-context tiers, one-hour
  cache writes); output price x OUTPUT_MULT = 1.5 (long-context output tier).
- max_tokens must be set; reasoning/thinking tokens count against it (OpenAI max_completion_tokens/max_output_tokens,
  Anthropic max_tokens).
- Prices: providers.PRICES for direct APIs; for OpenRouter the pinned snapshot stimuli/openrouter_prices.json
  (fetch_openrouter_prices.py: maximum over all endpoints; a missing prompt/completion price or a nonzero price in any
  other billing dimension is rejected). A gate loads the snapshot once, and the ledger records its SHA-256; a ledger
  opened with another snapshot is refused. A model without a price is not dispatched (BOUND_UNAVAILABLE).

One provider attempt per admission. `no_retry_router()` gives direct SDK clients max_retries=0 and replaces the
OpenRouter backend's six-attempt loop by one `chat.completions.create` call with the same response parser
(SingleAttemptOpenRouter). A retry is a new, separately admitted call (here: a failed episode retried on resume).

Admission: spent + bounds in flight + bound <= budget. Budgets must be finite and nonnegative.

Ledger (`<out>.spend.jsonl`, or one file per shared pool), one JSON object per line, fsynced:
- open:   first line, written when the ledger is created; opening balance = spend already recorded in the output rows
          (charged), price snapshot SHA-256. A ledger whose rows show more spend than it holds is refused (unreconciled).
- admit:  written and fsynced BEFORE the request is sent: call id, model, request SHA-256, bound.
- settle: after the call: ok (reported cost <= bound; charged the cost), overrun (cost > bound; charged the cost; stops
          all further dispatch, also after a restart, until a dated amendment), unpriced (no cost reported; charged the
          bound; stops), rejected (HTTP status in NOT_BILLED; charged 0), unknown (any other exception: timeout, 5xx,
          connection loss; charged the bound).
- An admit without a settle (crash, power loss, kill after dispatch) is charged its full bound on every restart until
  a human reconciles it against the provider ledger.
Spent = opening + charged settlements + bounds of unsettled admissions.

Single owner. A gate holds an exclusive lock file `<ledger>.lock` (pid, time) for its lifetime; a second gate on the
same ledger, in this or another process, is refused. A lock left by a crash is reported with its pid and must be
removed by hand after checking that no such process runs (explicit stale-lock recovery).

Guarantee: total charges <= budget, provided each provider bills at most the bound (honours max_tokens; bills no input
beyond the request bytes + 4,000 tokens; no price or billing dimension beyond the snapshot) and does not bill requests
it rejects with a NOT_BILLED status. A detected breach stops dispatch. Reconcile with the provider ledgers
(api_ledger.py) after each run.

Spending stops end an episode with one of SPEND_ENDS; such roots are failures (never observed zeros) and are retried
on resume (`root_failure`). `ledger_flags(path)` lets a runner refuse to report success when a recorded overrun or
unpriced call exists, even with nothing left to run.
"""
from __future__ import annotations

import atexit
import datetime as dt
import hashlib
import json
import math
import os
import threading
import uuid

import providers
from run_t3 import SpendStop, cost_of

HERE = os.path.dirname(os.path.abspath(__file__))
OR_PRICES = os.path.join(HERE, "stimuli", "openrouter_prices.json")
OVERHEAD_TOKENS = 4000
INPUT_MULT, OUTPUT_MULT = 2.0, 1.5
SPEND_ENDS = {"BUDGET_STOP", "UNPRICED_USAGE", "RESERVE_EXCEEDED", "BOUND_UNAVAILABLE"}
# HTTP statuses taken as unbilled rejections (request refused before generation). Stated assumption of the cap.
NOT_BILLED = {400, 401, 402, 403, 404, 413, 422, 429}


class BoundUnavailable(ValueError):
    pass


class LedgerError(RuntimeError):
    pass


def _finite_nonneg(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0


def load_prices(path: str = OR_PRICES) -> tuple[dict, str | None]:
    """(model -> prices, SHA-256 of the file); ({}, None) if there is no snapshot."""
    if not os.path.exists(path):
        return {}, None
    with open(path, "rb") as f:
        raw = f.read()
    models = json.loads(raw)["models"]
    for m, p in models.items():
        for k in ("input", "output"):
            if not _finite_nonneg(p.get(k)):
                raise BoundUnavailable(f"{m}: {k} price missing or invalid in the snapshot")
        if p.get("cache_write") is not None and not _finite_nonneg(p["cache_write"]):
            raise BoundUnavailable(f"{m}: cache_write price invalid in the snapshot")
    return models, hashlib.sha256(raw).hexdigest()


def price_max(model: str, prices: dict | None = None) -> tuple[float, float]:
    """(input, output) USD per 1M tokens, worst case."""
    if providers.api_for(model) == "openrouter":
        p = (load_prices()[0] if prices is None else prices).get(model)
        if p is None:
            raise BoundUnavailable(f"no pinned OpenRouter price for {model}")
        return max(INPUT_MULT * p["input"], p.get("cache_write") or 0.0), OUTPUT_MULT * p["output"]
    key = next((k for k in sorted(providers.PRICES, key=len, reverse=True)
                if model == k or model.startswith(k + "-")), None)
    if key is None:
        raise BoundUnavailable(f"no direct price for {model}")
    pi, po, _ = providers.PRICES[key]
    return INPUT_MULT * pi, OUTPUT_MULT * po


def request_bound(req: dict, prices: dict | None = None) -> float:
    out = req.get("max_tokens")
    if not isinstance(out, int) or isinstance(out, bool) or out <= 0:
        raise BoundUnavailable("request has no positive integer max_tokens")
    pin, pout = price_max(req["model"], prices)
    tokens_in = len(json.dumps(req, ensure_ascii=False).encode("utf-8")) + OVERHEAD_TOKENS
    return (tokens_in * pin + out * pout) / 1e6


def not_billed(exc: BaseException) -> bool:
    return getattr(exc, "status_code", None) in NOT_BILLED


class SingleAttemptOpenRouter:
    """run_episodes.OpenRouterBackend without its retry loop: one create call, same parser (Codex round 3, S1)."""

    def __init__(self, inner):
        self.inner = inner
        self.client = inner.client

    def call(self, req: dict) -> dict:
        return self.inner._parse(self.client.chat.completions.create(**req))


def no_retry_router() -> "providers.Router":
    """providers.Router whose backends make exactly one provider attempt per call."""
    r = providers.Router()
    get = r._get

    def _get(api):
        b = get(api)
        if api == "openrouter":
            if not isinstance(b, SingleAttemptOpenRouter):
                b = SingleAttemptOpenRouter(b)
                with r._lock:
                    r._backends[api] = b
        elif getattr(b.client, "max_retries", 0) != 0:
            b.client = b.client.with_options(max_retries=0)
        return b
    r._get = _get
    return r


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def read_ledger(path: str | None) -> dict:
    """Totals from a ledger: spent (opening + charged + unsettled bounds), flags, counts, price snapshot."""
    st = {"spent": 0.0, "overrun": False, "unpriced": False, "calls": 0, "pending": [], "prices_sha256": None,
          "exists": bool(path and os.path.exists(path))}
    if not st["exists"]:
        return st
    admits, settled = {}, set()
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                raise LedgerError(f"{path}:{n}: unreadable line (crash during a write?); reconcile by hand")
            kind = e.get("kind")
            if n == 1 and kind != "open":
                raise LedgerError(f"{path}: first line is not an open record")
            if kind == "open":
                if n != 1 or not _finite_nonneg(e.get("opening")):
                    raise LedgerError(f"{path}:{n}: bad open record")
                st["spent"] += e["opening"]
                st["prices_sha256"] = e.get("prices_sha256")
            elif kind == "admit":
                if not _finite_nonneg(e.get("bound")) or e.get("id") in admits:
                    raise LedgerError(f"{path}:{n}: bad admit record")
                admits[e["id"]] = e["bound"]
            elif kind == "settle":
                if e.get("id") not in admits or e["id"] in settled or not _finite_nonneg(e.get("charged")) \
                        or e.get("status") not in {"ok", "overrun", "unpriced", "rejected", "unknown"}:
                    raise LedgerError(f"{path}:{n}: bad settle record")
                settled.add(e["id"])
                st["spent"] += e["charged"]
                st["overrun"] |= e["status"] == "overrun"
                st["unpriced"] |= e["status"] == "unpriced"
                st["calls"] += 1
            else:
                raise LedgerError(f"{path}:{n}: unknown record kind")
    st["pending"] = sorted(set(admits) - settled)
    st["spent"] += sum(admits[i] for i in st["pending"])
    return st


def ledger_flags(path: str | None) -> str | None:
    """RESERVE_EXCEEDED / UNPRICED_USAGE if the ledger records one, else None."""
    st = read_ledger(path)
    return "RESERVE_EXCEEDED" if st["overrun"] else "UNPRICED_USAGE" if st["unpriced"] else None


def _pid_alive(pid: int) -> bool:
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class ReservingSpendGate:
    def __init__(self, budget: float | None, spent: float, unpriced: bool, *, ledger: str | None = None,
                 bound=None, prices_path: str = OR_PRICES):
        if budget is not None and not _finite_nonneg(budget):
            raise ValueError("budget must be finite and nonnegative")
        if not _finite_nonneg(spent):
            raise ValueError("recorded spend must be finite and nonnegative")
        self.prices, self.prices_sha256 = load_prices(prices_path)
        if bound is None or bound is request_bound:
            bound = lambda req: request_bound(req, self.prices)
        self.budget, self.ledger, self.bound = budget, ledger, bound
        self.lock = threading.Lock()
        self.lockfile = None
        self.in_flight = 0.0
        self.last_bound = 0.0
        if ledger:
            self._acquire()
            try:
                self._open(spent)
            except BaseException:
                self.close()
                raise
            st = read_ledger(ledger)
            self.spent, self.overrun, self.unpriced = st["spent"], st["overrun"], unpriced or st["unpriced"]
            self.pending_at_start = st["pending"]
        else:
            self.spent, self.overrun, self.unpriced, self.pending_at_start = spent, False, unpriced, []

    # -- ledger ownership -------------------------------------------------------------------------------------------
    def _acquire(self) -> None:
        path = self.ledger + ".lock"
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                with open(path, encoding="utf-8") as f:
                    info = json.load(f)
            except Exception:
                info = {}
            pid = info.get("pid")
            state = "running" if isinstance(pid, int) and _pid_alive(pid) else "not running (stale)"
            raise LedgerError(f"ledger {self.ledger} is locked by pid {pid} since {info.get('since')} ({state}). "
                              f"One owner per ledger; if no such process runs, delete {path} by hand.")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "since": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}, f)
        self.lockfile = path
        atexit.register(self.close)

    def close(self) -> None:
        if self.lockfile:
            try:
                os.remove(self.lockfile)
            except FileNotFoundError:
                pass
            self.lockfile = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _write(self, rec: dict) -> None:
        with open(self.ledger, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def _open(self, spent: float) -> None:
        st = read_ledger(self.ledger)
        if not st["exists"]:
            self._write({"kind": "open", "opening": spent, "prices_sha256": self.prices_sha256,
                         "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
            return
        if st["prices_sha256"] != self.prices_sha256:
            raise LedgerError(f"{self.ledger}: opened with another OpenRouter price snapshot; a new snapshot needs a "
                              "new ledger and a dated amendment")
        if spent > st["spent"] + 1e-9:
            raise LedgerError(f"{self.ledger}: output rows record ${spent:.4f}, the ledger ${st['spent']:.4f}; "
                              "reconcile before resuming")

    # -- admission --------------------------------------------------------------------------------------------------
    def _stop_reason(self, extra: float = 0.0) -> str | None:
        if self.overrun:
            return "RESERVE_EXCEEDED"
        if self.budget is None:
            return None
        if self.unpriced:
            return "UNPRICED_USAGE"
        if self.spent + self.in_flight + extra > self.budget + 1e-12:
            return "BUDGET_STOP"
        return None

    def stop_reason(self) -> str | None:
        """Reason no further call can be admitted (checked with the largest bound admitted so far)."""
        with self.lock:
            return self._stop_reason(self.last_bound)

    def flags(self) -> str | None:
        """A recorded accounting violation (overrun or unpriced call), whatever the budget."""
        with self.lock:
            return "RESERVE_EXCEEDED" if self.overrun else "UNPRICED_USAGE" if self.unpriced else None

    def _settle(self, cid: str, b: float, status: str, charged: float, cost) -> None:
        # Lock held. The admission's bound leaves in_flight and the charge enters spent.
        self.in_flight -= b
        self.spent += charged
        if self.ledger:
            self._write({"kind": "settle", "id": cid, "status": status, "cost": cost, "charged": charged})

    def call(self, call, req: dict) -> dict:
        try:
            b = self.bound(req)
        except BoundUnavailable:
            raise SpendStop("BOUND_UNAVAILABLE")
        if not _finite_nonneg(b):
            raise SpendStop("BOUND_UNAVAILABLE")
        cid = uuid.uuid4().hex
        with self.lock:
            if self.ledger and not self.lockfile:
                raise LedgerError("gate is closed")
            stop = self._stop_reason(b)
            if stop:
                raise SpendStop(stop)
            if self.ledger:  # durable before dispatch
                self._write({"kind": "admit", "id": cid, "model": req.get("model"), "request_sha256": _sha(req),
                             "bound": b})
            self.in_flight += b
            self.last_bound = max(self.last_bound, b)
        try:
            res = call(req)
        except BaseException as exc:
            with self.lock:
                if not_billed(exc):
                    self._settle(cid, b, "rejected", 0.0, None)
                else:
                    self._settle(cid, b, "unknown", b, None)
            raise
        with self.lock:
            cost = cost_of(res)
            if cost is None or not _finite_nonneg(cost):
                self.unpriced = True
                self._settle(cid, b, "unpriced", b, None)
            elif cost > b + 1e-12:
                self.overrun = True
                self._settle(cid, b, "overrun", cost, cost)
            else:
                self._settle(cid, b, "ok", cost, cost)
        return res


def root_failure(row: dict, base=None) -> str | None:
    """run_t3.root_failure plus every spending stop of this gate, in the shared trace or any branch."""
    import run_t3
    err = (base or run_t3.root_failure)(row)
    if err:
        return err
    shared = row.get("shared") or {}
    if shared.get("end") in SPEND_ENDS:
        return shared["end"]
    traces = [shared] + list((row.get("branches") or {}).values())
    for i, trace in enumerate(traces):
        if i and trace.get("end") in SPEND_ENDS:
            return "Incomplete root at spending limit"
        for step in trace.get("steps", []):
            for ev in step.get("events", []):
                if ev.get("backup_status") in SPEND_ENDS:
                    return "Incomplete root at spending limit"
    return None
