from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List

from .datasources import CovalentClient
from .prices import CoingeckoPrices


TRANSFER_TOPIC0 = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def _parse_iso(ts: str | None) -> int:
    if not ts:
        return 0
    try:
        return int(datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp())
    except Exception:
        return 0


@dataclass
class TokenFlow:
    symbol: str
    address: str
    decimals: int
    received: float
    sent: float

    @property
    def net(self) -> float:
        return self.received - self.sent


def compute_token_level_pnl(covalent: CovalentClient, address: str, window_seconds: int = 30 * 24 * 3600) -> Dict[str, Any]:
    wallet = address.lower()
    now = int(datetime.now(timezone.utc).timestamp())
    since = now - window_seconds

    txs = covalent.get_address_transactions(wallet, page_size=1000) or []
    price_feed = CoingeckoPrices()

    flows: Dict[str, TokenFlow] = {}
    gas_spent_usd = 0.0
    for it in txs:
        ts = _parse_iso(it.get("block_signed_at"))
        if ts and ts < since:
            continue
        # Gas USD (если доступно)
        try:
            gas_spent_usd += float(it.get("fees_paid_usd", 0) or 0)
        except Exception:
            pass
        events = it.get("log_events") or []
        for ev in events:
            topics = ev.get("raw_log_topics") or []
            if not topics or topics[0].lower() != TRANSFER_TOPIC0:
                continue
            dec = ev.get("decoded") or {}
            params = {p.get("name"): p.get("value") for p in dec.get("params", [])}
            token_addr = (ev.get("sender_address") or "").lower()
            symbol = ev.get("sender_contract_ticker_symbol") or token_addr
            decimals = int(ev.get("sender_contract_decimals") or 18)
            value_raw = params.get("value")
            try:
                qty = int(value_raw) / (10 ** decimals)
            except Exception:
                continue
            from_addr = (params.get("from") or "").lower()
            to_addr = (params.get("to") or "").lower()
            flow = flows.get(token_addr)
            if flow is None:
                flow = TokenFlow(symbol=symbol, address=token_addr, decimals=decimals, received=0.0, sent=0.0)
                flows[token_addr] = flow
            if to_addr == wallet:
                flow.received += qty
            elif from_addr == wallet:
                flow.sent += qty

    # Оценка в USD по символу (стейблы — 1$, остальное пока None -> пропущено)
    items: List[Dict[str, Any]] = []
    total_net_usd = 0.0
    for f in flows.values():
        price = price_feed.get_price_usd(f.symbol.upper()) or price_feed.get_price_usd_by_contract(covalent.chain_id, f.address)
        if price is None:
            usd_received = None
            usd_sent = None
            usd_net = None
        else:
            usd_received = f.received * price
            usd_sent = f.sent * price
            usd_net = usd_received - usd_sent
            total_net_usd += usd_net
        items.append({
            "token": f.symbol,
            "address": f.address,
            "received": f.received,
            "sent": f.sent,
            "net": f.net,
            "price_usd": price,
            "net_usd": usd_net,
        })

    total_net_usd_after_gas = total_net_usd - gas_spent_usd
    denom = abs(total_net_usd) + gas_spent_usd + 1e-6
    roi = total_net_usd_after_gas / denom if denom > 0 else 0.0

    return {
        "address": address,
        "window_seconds": window_seconds,
        "items": items,
        "gas_spent_usd": gas_spent_usd,
        "net_usd": total_net_usd_after_gas,
        "roi": roi,
    }


