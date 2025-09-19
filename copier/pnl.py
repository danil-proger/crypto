from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from eth_utils import to_checksum_address

from .datasources import CovalentClient


TRANSFER_TOPIC0 = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def _parse_iso(ts: Optional[str]) -> int:
    if not ts:
        return 0
    try:
        return int(datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp())
    except Exception:
        return 0


@dataclass
class StableFlow:
    token: str
    inflow_usd: float
    outflow_usd: float

    @property
    def net_usd(self) -> float:
        return self.inflow_usd - self.outflow_usd


def _get_stables_for_chain(chain_id: int) -> Dict[str, int]:
    # address -> decimals
    if chain_id == 1:
        return {
            "0x6b175474e89094c44da98b954eedeac495271d0f": 18,  # DAI
            "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": 6,   # USDC
            "0xdac17f958d2ee523a2206206994597c13d831ec7": 6,   # USDT
        }
    return {}


def _read_param(decoded: Dict[str, Any], name: str) -> Optional[str]:
    if not decoded:
        return None
    params = decoded.get("params") or []
    for p in params:
        if p.get("name") == name:
            return p.get("value")
    return None


def compute_stablecoin_pnl(
    covalent: CovalentClient,
    address: str,
    window_seconds: int = 30 * 24 * 3600,
) -> Dict[str, Any]:
    wallet = address.lower()
    now = int(datetime.now(timezone.utc).timestamp())
    since = now - window_seconds

    txs = covalent.get_address_transactions(wallet, page_size=1000) or []
    stables = _get_stables_for_chain(covalent.chain_id)

    token_to_flow: Dict[str, StableFlow] = {}
    for it in txs:
        ts = _parse_iso(it.get("block_signed_at"))
        if ts and ts < since:
            continue
        events = it.get("log_events") or []
        for ev in events:
            # Check Transfer
            topics = ev.get("raw_log_topics") or []
            topic0 = topics[0].lower() if topics else ""
            if topic0 != TRANSFER_TOPIC0:
                continue
            token_addr = (ev.get("sender_address") or ev.get("sender" ) or "").lower()
            symbol = ev.get("sender_contract_ticker_symbol") or ""
            if token_addr not in stables and symbol.upper() not in {"USDC", "USDT", "DAI"}:
                continue

            decoded = ev.get("decoded") or {}
            from_addr = str(_read_param(decoded, "from") or "").lower()
            to_addr = str(_read_param(decoded, "to") or "").lower()
            raw_value = _read_param(decoded, "value")
            try:
                amount = int(raw_value)
            except Exception:
                continue
            decimals = stables.get(token_addr, ev.get("sender_contract_decimals") or 18)
            qty = amount / (10 ** int(decimals))

            flow = token_to_flow.setdefault(symbol or token_addr, StableFlow(token=symbol or token_addr, inflow_usd=0.0, outflow_usd=0.0))
            if to_addr == wallet:
                flow.inflow_usd += qty  # ~1 USD per unit
            elif from_addr == wallet:
                flow.outflow_usd += qty

    flows = list(token_to_flow.values())
    total_in = sum(f.inflow_usd for f in flows)
    total_out = sum(f.outflow_usd for f in flows)
    net = total_in - total_out
    denom = total_out if total_out > 0 else (abs(net) + 1e-6)
    roi = net / denom if denom > 0 else 0.0

    return {
        "address": address,
        "window_seconds": window_seconds,
        "stable_flows": [
            {"token": f.token, "inflow_usd": f.inflow_usd, "outflow_usd": f.outflow_usd, "net_usd": f.net_usd}
            for f in flows
        ],
        "total_in_usd": total_in,
        "total_out_usd": total_out,
        "net_pnl_usd": net,
        "roi": roi,
    }


