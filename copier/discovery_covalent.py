import logging
from collections import Counter
from typing import List, Set

from .datasources import CovalentClient
from eth_utils import to_checksum_address
from .routers import get_known_router_addresses


class CovalentDexActivityScanner:
    """Сканирует недавние tx к роутерам (по Covalent) и собирает активные адреса-отправители."""

    def __init__(self, covalent: CovalentClient, max_tx_per_router: int = 500, min_txs: int = 3) -> None:
        self.covalent = covalent
        self.logger = logging.getLogger(self.__class__.__name__)
        self.max_tx_per_router = max_tx_per_router
        self.min_txs = min_txs
        self.router_set: Set[str] = get_known_router_addresses(self.covalent.chain_id)

    def scan(self) -> List[str]:
        counter: Counter[str] = Counter()
        for router in self.router_set:
            router_cs = to_checksum_address(router)
            items = self.covalent.get_address_transactions(router_cs, page_size=self.max_tx_per_router) or []
            for it in items:
                frm = (it.get("from_address") or it.get("from"))
                to_ = (it.get("to_address") or it.get("to"))
                if not frm or not to_:
                    continue
                if to_.lower() != router.lower():
                    continue
                counter[frm.lower()] += 1
        candidates = [addr for addr, cnt in counter.items() if cnt >= self.min_txs]
        self.logger.info("Covalent scanner: %d candidates (min_txs=%d)", len(candidates), self.min_txs)
        return candidates


