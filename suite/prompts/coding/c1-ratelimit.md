Write a Python 3.12 module, standard library only, that contains the class `RateLimiter` described below. It is a sliding-window-log rate limiter.

```
RateLimiter(limit: int, window: float)
RateLimiter.allow(client_id: str, cost: int = 1, now: float | None = None) -> tuple[bool, float]
len(limiter) -> int          # number of client ids currently tracked
```

Rules:

1. A client's log holds the accepted requests as (timestamp, cost) pairs. A log entry is live at time `t` when `timestamp > t - window` (so an entry stops being live exactly at `timestamp + window`).
2. `allow` takes `now` from the argument, or from `time.monotonic()` when it is `None`. Time never goes backwards for one client: if `now` is smaller than the largest timestamp already accepted for that client, use that largest timestamp as `now` for this call.
3. If `cost > limit` the request can never succeed: return `(False, float("inf"))` and record nothing.
4. If the live cost of the client plus `cost` is at most `limit`: record `(now, cost)` and return `(True, 0.0)`.
5. Otherwise return `(False, retry_after)` and record nothing. `retry_after` is the smallest `delta >= 0` such that, if no other request arrived, a request of this `cost` made at `now + delta` would be accepted.
6. A client is tracked only while it has live entries. A rejected request never makes a client tracked. After every call to `allow` (for any client), every client that has no live entry at that call's `now` argument value (before any skew correction) must be dropped, so `len(limiter)` stays bounded when many different client ids arrive. Do this without background threads or timers and with amortized O(log n) work or better per call (do not scan every client on every call).
7. `allow` must be safe to call from many threads at once.

Your reply must contain exactly one fenced code block, tagged `python`, with the complete module (the class and anything it needs). No tests, no example usage, no other fenced code blocks. Explain nothing after the block.
