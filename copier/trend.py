from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class Candle:
    start: int
    end: int
    open: float
    high: float
    low: float
    close: float
    volume_usd: float
    entrants: List[str] | None = None
    close_price_ratio: float | None = None  # price token1 per token0


def _sqrt_price_x96_to_price_ratio(sqrt_price_x96: int) -> float:
    # price1per0 = (sqrtP^2) / 2^192
    return (sqrt_price_x96 / (2 ** 96)) ** 2


def build_time_bars(swaps: List[Dict], bucket_seconds: int) -> List[Candle]:
    if not swaps:
        return []
    swaps_sorted = sorted(swaps, key=lambda s: int(s["timestamp"]))
    start_ts = (int(swaps_sorted[0]["timestamp"]) // bucket_seconds) * bucket_seconds
    end_ts = (int(swaps_sorted[-1]["timestamp"]) // bucket_seconds) * bucket_seconds + bucket_seconds

    buckets: Dict[int, List[Dict]] = {}
    for s in swaps_sorted:
        ts = int(s["timestamp"]) // bucket_seconds * bucket_seconds
        buckets.setdefault(ts, []).append(s)

    bars: List[Candle] = []
    last_close_ratio: float | None = None
    for ts in range(start_ts, end_ts, bucket_seconds):
        bucket = buckets.get(ts, [])
        if not bucket:
            if last_close_ratio is None:
                continue
            bars.append(Candle(start=ts, end=ts + bucket_seconds, open=last_close_ratio, high=last_close_ratio, low=last_close_ratio, close=last_close_ratio, volume_usd=0.0, close_price_ratio=last_close_ratio))
            continue
        vol = sum(float(x.get("amountUSD", 0.0) or 0.0) for x in bucket)
        # close по последнему swap в бакете
        last_swap = bucket[-1]
        sqrt_px = int(last_swap.get("sqrtPriceX96", 0))
        close_ratio = _sqrt_price_x96_to_price_ratio(sqrt_px) if sqrt_px else (last_close_ratio or 1.0)
        if last_close_ratio is None:
            last_close_ratio = close_ratio
        open_ratio = last_close_ratio
        high = max(open_ratio, close_ratio)
        low = min(open_ratio, close_ratio)
        bars.append(Candle(start=ts, end=ts + bucket_seconds, open=open_ratio, high=high, low=low, close=close_ratio, volume_usd=abs(vol), close_price_ratio=close_ratio))
        last_close_ratio = close_ratio
    return bars


def detect_big_candles(bars: List[Candle], vol_threshold_usd: float, body_threshold_pct: float = 2.0) -> List[Candle]:
    big: List[Candle] = []
    for c in bars:
        body_pct = 0.0 if c.open == 0 else abs(c.close - c.open) / max(1e-9, c.open) * 100.0
        if c.volume_usd >= vol_threshold_usd and body_pct >= body_threshold_pct:
            big.append(c)
    return big


def extract_entrants(swaps: List[Dict], candle: Candle) -> List[str]:
    entrants: Dict[str, int] = {}
    for s in swaps:
        ts = int(s["timestamp"])
        if ts < candle.start or ts >= candle.end:
            continue
        origin = (s.get("origin") or s.get("sender") or "").lower()
        if not origin:
            continue
        entrants[origin] = entrants.get(origin, 0) + 1
    return sorted(entrants.keys())


def compute_entrants_roi(swaps: List[Dict], candle: Candle) -> List[Tuple[str, float]]:
    # price at end of candle
    end_price_ratio: float | None = None
    last_swap_in_candle = None
    for s in swaps:
        ts = int(s["timestamp"])
        if ts < candle.start or ts >= candle.end:
            continue
        last_swap_in_candle = s
    if last_swap_in_candle is not None:
        sqrt_px = int(last_swap_in_candle.get("sqrtPriceX96", 0))
        end_price_ratio = _sqrt_price_x96_to_price_ratio(sqrt_px) if sqrt_px else candle.close_price_ratio
    else:
        end_price_ratio = candle.close_price_ratio
    if end_price_ratio is None:
        return []

    first_trade_by_origin: Dict[str, Dict] = {}
    for s in swaps:
        ts = int(s["timestamp"])
        if ts < candle.start or ts >= candle.end:
            continue
        origin = (s.get("origin") or s.get("sender") or "").lower()
        if not origin:
            continue
        if origin not in first_trade_by_origin:
            first_trade_by_origin[origin] = s

    results: List[Tuple[str, float]] = []
    for origin, s in first_trade_by_origin.items():
        sqrt_px = int(s.get("sqrtPriceX96", 0))
        entry_ratio = _sqrt_price_x96_to_price_ratio(sqrt_px) if sqrt_px else end_price_ratio
        # Направление: если amount0 < 0, пользователь платит token0, получает token1 (лонг token1)
        amount0 = float(s.get("amount0", 0) or 0)
        amount1 = float(s.get("amount1", 0) or 0)
        if amount0 < 0:  # купил token1
            roi = (end_price_ratio / entry_ratio) - 1.0
        elif amount1 < 0:  # купил token0
            roi = (entry_ratio / end_price_ratio) - 1.0
        else:
            roi = 0.0
        results.append((origin, roi))
    return results



