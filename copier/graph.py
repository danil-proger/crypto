import logging
from typing import Any, Dict, List, Optional

import requests


class GraphQLClient:
    def __init__(self, url: str, timeout: int = 30) -> None:
        self.url = url
        self.timeout = timeout
        self.logger = logging.getLogger(self.__class__.__name__)

    def query(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = {"query": query, "variables": variables or {}}
        resp = requests.post(self.url, json=payload, timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"GraphQL HTTP {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        if data.get("errors"):
            raise RuntimeError(f"GraphQL errors: {data['errors']}")
        return data.get("data", {})

    def fetch_swaps(self, pool_id: str, start_ts: int, end_ts: int, page_size: int = 1000) -> List[Dict[str, Any]]:
        swaps: List[Dict[str, Any]] = []
        skip = 0
        q = (
            "query($pool: String!, $start: Int!, $end: Int!, $first: Int!, $skip: Int!) {"
            "  swaps("
            "    where: { pool: $pool, timestamp_gte: $start, timestamp_lt: $end }"
            "    orderBy: timestamp"
            "    orderDirection: asc"
            "    first: $first"
            "    skip: $skip"
            "  ) {"
            "    id"
            "    timestamp"
            "    sqrtPriceX96"
            "    amountUSD"
            "    amount0"
            "    amount1"
            "    sender"
            "    origin"
            "  }"
            "}"
        )
        while True:
            vars_ = {"pool": pool_id, "start": start_ts, "end": end_ts, "first": page_size, "skip": skip}
            data = self.query(q, vars_)
            part = data.get("swaps", [])
            if not part:
                break
            swaps.extend(part)
            if len(part) < page_size:
                break
            skip += page_size
        return swaps

    def fetch_pool_info(self, pool_id: str) -> Dict[str, Any]:
        q = (
            "query($id: ID!) {"
            "  pool(id: $id) {"
            "    id"
            "    token0 { id decimals symbol }"
            "    token1 { id decimals symbol }"
            "  }"
            "}"
        )
        data = self.query(q, {"id": pool_id})
        pool = data.get("pool")
        if not pool:
            raise RuntimeError(f"Pool not found: {pool_id}")
        return pool

    def fetch_top_pools(self, first: int = 50) -> List[Dict[str, Any]]:
        q = (
            "query($first: Int!) {"
            "  pools(first: $first, orderBy: volumeUSD, orderDirection: desc) {"
            "    id"
            "    volumeUSD"
            "    totalValueLockedUSD"
            "    feeTier"
            "    token0 { id symbol decimals }"
            "    token1 { id symbol decimals }"
            "  }"
            "}"
        )
        data = self.query(q, {"first": first})
        return data.get("pools", [])


