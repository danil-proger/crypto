import logging
from typing import Dict, List

from web3 import Web3
from .routers import get_known_router_addresses
from .calldata import decode_uniswap_swap


class ConfirmedLeaderTracker:
    def __init__(self, web3: Web3, leader_addresses: List[str], poll_interval_seconds: int) -> None:
        self.web3 = web3
        self.logger = logging.getLogger(self.__class__.__name__)
        self.leaders = set(addr.lower() for addr in leader_addresses)
        self.poll_interval_seconds = poll_interval_seconds
        self._last_block = max(self.web3.eth.block_number - 1, 0)
        self._router_set = get_known_router_addresses(self.web3.eth.chain_id)

    def poll_once(self) -> List[Dict]:
        latest = self.web3.eth.block_number
        if latest <= self._last_block:
            return []

        candidates: List[Dict] = []
        for block_number in range(self._last_block + 1, latest + 1):
            block = self.web3.eth.get_block(block_number, full_transactions=True)
            for tx in block["transactions"]:
                frm = tx["from"].lower()
                if frm in self.leaders:
                    # Фильтрация по известным роутерам (если адрес назначения известен как DEX-роутер)
                    to_addr = tx.get("to")
                    if to_addr is not None and to_addr.lower() not in self._router_set:
                        continue
                    # Ограничимся базовой информацией. Дальше можно добавить декодирование calldata/логов
                    decoded = decode_uniswap_swap(self.web3, to_addr, tx.get("input", "0x"))
                    base = {
                        "hash": tx["hash"].hex(),
                        "from": frm,
                        "to": to_addr,
                        "value": int(tx.get("value", 0)),
                        "blockNumber": block_number,
                        "input": tx.get("input", "0x"),
                        "gas": int(tx.get("gas", 0)),
                        "maxFeePerGas": int(tx.get("maxFeePerGas", 0)) if tx.get("maxFeePerGas") is not None else None,
                        "maxPriorityFeePerGas": int(tx.get("maxPriorityFeePerGas", 0)) if tx.get("maxPriorityFeePerGas") is not None else None,
                    }
                    if decoded is not None:
                        base["decoded"] = decoded
                    candidates.append(base)

        self._last_block = latest
        if candidates:
            self.logger.info("Found %d leader txs up to block %s", len(candidates), latest)
        return candidates


