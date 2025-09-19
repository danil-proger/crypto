import time
from typing import Dict, Optional

import requests
from cachetools import TTLCache


class CoingeckoPrices:
    def __init__(self, ttl_seconds: int = 3600) -> None:
        self.cache: TTLCache[str, float] = TTLCache(maxsize=10000, ttl=ttl_seconds)
        self.addr_cache: TTLCache[str, float] = TTLCache(maxsize=10000, ttl=ttl_seconds)

    def get_price_usd(self, symbol_upper: str) -> Optional[float]:
        key = symbol_upper.upper()
        if key in self.cache:
            return self.cache[key]
        # Простая маппа популярных стейблов
        if key in {"USDC", "USDT", "DAI"}:
            self.cache[key] = 1.0
            return 1.0
        # Поиск по Coingecko simple/price по символу — может быть неоднозначным; в MVP можно пропускать
        return None

    def get_price_usd_by_contract(self, chain_id: int, contract_address: str) -> Optional[float]:
        key = f"{chain_id}:{contract_address.lower()}"
        if key in self.addr_cache:
            return self.addr_cache[key]
        platform = {
            1: "ethereum",
            56: "binance-smart-chain",
            137: "polygon-pos",
            42161: "arbitrum-one",
            10: "optimistic-ethereum",
        }.get(chain_id)
        if not platform:
            return None
        try:
            url = f"https://api.coingecko.com/api/v3/simple/token_price/{platform}"
            params = {"contract_addresses": contract_address, "vs_currencies": "usd"}
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code != 200:
                return None
            data = resp.json()
            price = data.get(contract_address.lower(), {}).get("usd")
            if isinstance(price, (int, float)):
                self.addr_cache[key] = float(price)
                return float(price)
        except Exception:
            return None
        return None


