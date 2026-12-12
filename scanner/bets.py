"""A short daily history of each company's bet, so the site can say what changed.

Each day keeps, per company: the growth the price needs, the company's growth record,
the price and the label. About six weeks are kept; the site compares today with the
day closest to a week earlier.
"""
from __future__ import annotations

import json
import math
from datetime import date, timedelta
from pathlib import Path

KEEP_DAYS = 45
BAND = 0.03  # same band the pages use: a bet up to 3 pts above the record still counts as fair


def label(g, rec) -> str | None:
    """'cheap' (priced for no growth), 'fair' (within the record + 3 pts), 'beat' (needs more than its record)."""
    if g is None or not math.isfinite(g):
        return None
    if g <= 0:
        return "cheap"
    if rec is None:
        return "needs"
    return "fair" if g <= max(0.0, rec) + BAND else "beat"


def snapshot(rows) -> dict:
    out = {}
    for r in rows:
        g, rec = r.get("implied_g"), r.get("ref_g")
        px = r.get("price") or r.get("last")
        if g is None or not math.isfinite(g) or not px:
            continue
        out[r["ticker"]] = [round(g, 4), None if rec is None else round(rec, 4), round(px, 4), label(g, rec)]
    return out


def load(path: Path | None) -> dict:
    if path and path.exists():
        return json.loads(path.read_text())
    return {}


def save(path: Path, hist: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(hist, separators=(",", ":"), sort_keys=True))


def record(hist: dict, asof: str, snap: dict) -> dict:
    hist = {**hist, asof: snap}
    cutoff = (date.fromisoformat(asof) - timedelta(days=KEEP_DAYS)).isoformat()
    return {d: v for d, v in hist.items() if d >= cutoff}


def baseline(hist: dict, asof: str, days: int = 7) -> str | None:
    """The saved day closest to `days` before asof (never asof itself); None if there's no earlier day."""
    target = date.fromisoformat(asof) - timedelta(days=days)
    earlier = [d for d in hist if d < asof]
    if not earlier:
        return None
    return min(earlier, key=lambda d: (abs((date.fromisoformat(d) - target).days), d))


def prev_for_site(hist: dict, asof: str, days: int = 7) -> dict | None:
    """What the pages need to show this week's change: the baseline date and each company's [bet, label, price] then."""
    b = baseline(hist, asof, days)
    if not b:
        return None
    return {"date": b, "co": {t: [v[0], v[3], v[2]] for t, v in hist[b].items()}}
