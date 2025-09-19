import logging
from typing import Any, Dict, List, Optional

import requests
from eth_utils import is_address, to_checksum_address


class CovalentClient:
    """Мини-клиент для Covalent. Нужен API key в env COVALENT_API_KEY.

    Замечание: Для продакшена следует добавить ретраи/квоты/кэш.
    """

    def __init__(self, api_key: str, chain_id: int) -> None:
        self.api_key = api_key
        self.chain_id = chain_id
        self.logger = logging.getLogger(self.__class__.__name__)
        self.base = "https://api.covalenthq.com/v1"

    def get_address_transactions(self, address: str, page_size: int = 1000) -> Optional[List[Dict[str, Any]]]:
        try:
            addr_norm = to_checksum_address(address) if is_address(address) else address
        except Exception:
            addr_norm = address
        url = f"{self.base}/{self.chain_id}/address/{addr_norm}/transactions_v3/"
        params = {"key": self.api_key, "page-size": page_size}
        try:
            resp = requests.get(url, params=params, timeout=30)
        except Exception as e:
            self.logger.warning("Covalent request error: %s", e)
            return None
        if resp.status_code != 200:
            self.logger.warning("Covalent API error: %s %s", resp.status_code, resp.text[:200])
            return None
        data = resp.json()
        items = data.get("data", {}).get("items")
        if not isinstance(items, list):
            return None
        return items

    def get_address_portfolio(self, address: str) -> Optional[Dict[str, Any]]:
        try:
            addr_norm = to_checksum_address(address) if is_address(address) else address
        except Exception:
            addr_norm = address
        url = f"{self.base}/{self.chain_id}/address/{addr_norm}/portfolio_v2/"
        params = {"key": self.api_key}
        try:
            resp = requests.get(url, params=params, timeout=30)
        except Exception as e:
            self.logger.warning("Covalent request error: %s", e)
            return None
        if resp.status_code != 200:
            self.logger.warning("Covalent API error: %s %s", resp.status_code, resp.text[:200])
            return None
        return resp.json().get("data")


