import logging
from collections import Counter
from typing import Dict, Iterable, List, Set

from web3 import Web3

from .routers import get_known_router_addresses


class RecentDexActivityScanner:
    """Собирает активные адреса (from) по последним N блокам с вызовами DEX-роутеров.

    Это быстрый эвристический кандидат-генератор, не гарантирующий прибыльность.
    """

    def __init__(self, web3: Web3, lookback_blocks: int = 1000, min_txs: int = 3) -> None:
        self.web3 = web3
        self.logger = logging.getLogger(self.__class__.__name__)
        self.lookback_blocks = lookback_blocks
        self.min_txs = min_txs
        self.router_set: Set[str] = get_known_router_addresses(self.web3.eth.chain_id)

    def scan(self) -> List[str]:
        latest = self.web3.eth.block_number
        start = max(latest - self.lookback_blocks, 0)
        self.logger.info("Scanning blocks %s..%s for DEX activity", start, latest)
        counter: Counter[str] = Counter()

        for block_number in range(start, latest + 1):
            block = self.web3.eth.get_block(block_number, full_transactions=True)
            for tx in block["transactions"]:
                to_addr = tx.get("to")
                if to_addr is None:
                    continue
                if to_addr.lower() not in self.router_set:
                    continue
                frm = tx["from"].lower()
                counter[frm] += 1

        candidates = [addr for addr, cnt in counter.items() if cnt >= self.min_txs]
        self.logger.info("Found %d DEX-active addresses (min_txs=%d)", len(candidates), self.min_txs)
        return candidates


