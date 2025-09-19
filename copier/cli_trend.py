import json
import os
from typing import List, Tuple

from .graph import GraphQLClient
from .trend import build_time_bars, detect_big_candles, extract_entrants, compute_entrants_roi


UNISWAP_V3_SUBGRAPH = "https://api.thegraph.com/subgraphs/name/uniswap/uniswap-v3"


def run_trend_detection(pools: List[str], start_ts: int, end_ts: int, bucket: int = 300, vol_threshold_usd: float = 100000.0, body_threshold_pct: float = 2.0, output: str = "./outputs/trends.json") -> None:
    os.makedirs(os.path.dirname(output), exist_ok=True)
    client = GraphQLClient(UNISWAP_V3_SUBGRAPH)

    result = {}
    for pool in pools:
        swaps = client.fetch_swaps(pool_id=pool, start_ts=start_ts, end_ts=end_ts)
        bars = build_time_bars(swaps, bucket_seconds=bucket)
        big = detect_big_candles(bars, vol_threshold_usd=vol_threshold_usd, body_threshold_pct=body_threshold_pct)
        enriched = []
        for c in big:
            entrants = extract_entrants(swaps, c)
            c.entrants = entrants
            rois = compute_entrants_roi(swaps, c)
            entry_map = {addr: roi for addr, roi in rois}
            payload = c.__dict__.copy()
            payload["entrants_roi"] = entry_map
            enriched.append(payload)
        result[pool] = enriched

    with open(output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"Saved trend detection to {output}")


