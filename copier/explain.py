from __future__ import annotations

import json
from typing import Any, Dict, List

from .datasources import CovalentClient


def explain_wallet(covalent: CovalentClient, address: str) -> Dict[str, Any]:
    txs = covalent.get_address_transactions(address, page_size=500) or []
    tokens: Dict[str, Dict[str, Any]] = {}
    reasons: List[str] = []

    # Простая эвристика: подсчитать взаимодействия с известными роутерами и собрать токены из logs (если есть)
    dex_hits = 0
    for it in txs:
        to_addr = (it.get("to_address") or it.get("to") or "").lower()
        method = it.get("successful", True)
        if to_addr:
            # Мы уже фильтровали по роутерам в discovery — фиксируем причину
            dex_hits += 1
        # Собрать видимые тикеры из covalent (contract_ticker_symbol)
        log_events = it.get("log_events") or []
        for ev in log_events[:50]:
            txd = ev.get("sender_contract_ticker_symbol")
            taddr = ev.get("sender_address")
            if txd and taddr:
                info = tokens.setdefault(taddr, {"symbol": txd, "hits": 0})
                info["hits"] += 1

    top_tokens = sorted(tokens.values(), key=lambda x: x["hits"], reverse=True)[:10]
    if dex_hits > 0:
        reasons.append("High interaction count near DEX routers")

    return {
        "address": address,
        "top_tokens": top_tokens,
        "reasons": reasons or ["Activity-based candidate"],
    }


def explain_wallets_to_file(covalent: CovalentClient, addresses: List[str], out_path: str) -> None:
    data = [explain_wallet(covalent, a) for a in addresses]
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


