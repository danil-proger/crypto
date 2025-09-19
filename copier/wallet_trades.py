from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

from .datasources import CovalentClient
from .prices import CoingeckoPrices


TRANSFER_TOPIC0 = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def _parse_iso(ts: Optional[str]) -> int:
    if not ts:
        return 0
    try:
        return int(datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp())
    except Exception:
        return 0


@dataclass
class Transfer:
    token: str
    token_address: str
    decimals: int
    qty: float
    from_addr: str
    to_addr: str


@dataclass
class Swap:
    tx_hash: str
    timestamp: int
    token_in: str
    token_in_address: str
    amount_in: float
    token_out: str
    token_out_address: str
    amount_out: float
    amount_in_usd: Optional[float]
    amount_out_usd: Optional[float]
    gas_usd: float


def analyze_wallet_swaps(covalent: CovalentClient, wallet: str, page_size: int = 500) -> List[Swap]:
    wallet_l = wallet.lower()
    txs = covalent.get_address_transactions(wallet_l, page_size=page_size) or []
    prices = CoingeckoPrices()
    swaps: List[Swap] = []

    for it in txs:
        logs = it.get("log_events") or []
        transfers: List[Transfer] = []
        for ev in logs:
            topics = ev.get("raw_log_topics") or []
            if not topics or topics[0].lower() != TRANSFER_TOPIC0:
                continue
            dec = ev.get("decoded") or {}
            params = {p.get("name"): p.get("value") for p in dec.get("params", [])}
            token_addr = (ev.get("sender_address") or "").lower()
            symbol = ev.get("sender_contract_ticker_symbol") or token_addr
            decimals = int(ev.get("sender_contract_decimals") or 18)
            try:
                qty = int(params.get("value")) / (10 ** decimals)
            except Exception:
                continue
            transfers.append(
                Transfer(
                    token=symbol,
                    token_address=token_addr,
                    decimals=decimals,
                    qty=qty,
                    from_addr=(params.get("from") or "").lower(),
                    to_addr=(params.get("to") or "").lower(),
                )
            )
        if not transfers:
            continue
        # Определим потенциальный своп: есть исходящий и входящий трансфер разных токенов, где сторона — кошелек
        outs = [t for t in transfers if t.from_addr == wallet_l]
        ins = [t for t in transfers if t.to_addr == wallet_l]
        if not outs or not ins:
            continue
        # Выберем крупнейший out и крупнейший in как приближение к свопу
        out = max(outs, key=lambda t: t.qty)
        inn = max(ins, key=lambda t: t.qty)
        if out.token_address == inn.token_address:
            continue
        ts = _parse_iso(it.get("block_signed_at"))
        gas_usd = float(it.get("fees_paid_usd", 0) or 0)
        pin = prices.get_price_usd(out.token.upper()) or prices.get_price_usd_by_contract(covalent.chain_id, out.token_address)
        pout = prices.get_price_usd(inn.token.upper()) or prices.get_price_usd_by_contract(covalent.chain_id, inn.token_address)
        swaps.append(
            Swap(
                tx_hash=str(it.get("tx_hash")),
                timestamp=ts,
                token_in=out.token,
                token_in_address=out.token_address,
                amount_in=out.qty,
                token_out=inn.token,
                token_out_address=inn.token_address,
                amount_out=inn.qty,
                amount_in_usd=(out.qty * pin) if pin else None,
                amount_out_usd=(inn.qty * pout) if pout else None,
                gas_usd=gas_usd,
            )
        )

    # Отсортируем по времени
    swaps.sort(key=lambda s: s.timestamp)
    return swaps


