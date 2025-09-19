import json
import os
import time

from .graph import GraphQLClient
from .trend import build_time_bars, detect_big_candles, extract_entrants, compute_entrants_roi


UNISWAP_V3_SUBGRAPH = "https://api.thegraph.com/subgraphs/name/uniswap/uniswap-v3"


def run_auto_trend_catchers(output: str = "./outputs/trend_catchers.json") -> None:
    os.makedirs(os.path.dirname(output), exist_ok=True)
    g = GraphQLClient(UNISWAP_V3_SUBGRAPH)

    # 1) Топ пулов по объёму
    pools = g.fetch_top_pools(first=50)
    pool_ids = [p["id"] for p in pools]

    # 2) Интервал: последние 24 часа, свечи по 5 минут
    now = int(time.time())
    start_ts = now - 24 * 3600
    end_ts = now
    bucket = 300

    results = []
    for pool_id in pool_ids:
        swaps = g.fetch_swaps(pool_id=pool_id, start_ts=start_ts, end_ts=end_ts)
        bars = build_time_bars(swaps, bucket_seconds=bucket)
        # Эвристики: большой объём >= 100k USD, тело свечи >= 2%
        big = detect_big_candles(bars, vol_threshold_usd=100000.0, body_threshold_pct=2.0)
        if not big:
            continue
        for c in big:
            entrants = extract_entrants(swaps, c)
            rois = compute_entrants_roi(swaps, c)
            results.append({
                "pool": pool_id,
                "candle": {
                    "start": c.start,
                    "end": c.end,
                    "open": c.open,
                    "close": c.close,
                    "volume_usd": c.volume_usd,
                },
                "entrants": entrants,
                "entrants_roi": {addr: roi for addr, roi in rois},
            })

    with open(output, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"Saved trend catchers to {output}")


