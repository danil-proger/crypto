import csv
import json
import os
from typing import List

from web3 import Web3

from .config import load_config
from .web3_provider import create_web3_http
from .discovery import RecentDexActivityScanner
from .datasources import CovalentClient
from .discovery_covalent import CovalentDexActivityScanner
from .scoring import ScoringEngine, Trade


def run_discovery_and_score(output_dir: str = "./outputs", top_k: int = 100) -> None:
    os.makedirs(output_dir, exist_ok=True)
    config = load_config(os.environ.get("CONFIG_PATH", os.path.join(os.getcwd(), "config.yaml")))
    covalent_key = os.environ.get("COVALENT_API_KEY")
    if not covalent_key:
        raise RuntimeError("COVALENT_API_KEY is required for scoring")
    # Попытка RPC, но не блокируемся
    try:
        web3 = create_web3_http(config.rpc)
        chain_id = web3.eth.chain_id
    except Exception:
        web3 = None
        chain_id = 1
    covalent = CovalentClient(api_key=covalent_key, chain_id=chain_id)

    # Приоритет сканера на Covalent (без RPC)
    candidates = CovalentDexActivityScanner(covalent=covalent, max_tx_per_router=500, min_txs=3).scan()
    if not candidates and web3 is not None:
        # Фолбэк на ончейн, если вдруг Covalent пуст
        candidates = RecentDexActivityScanner(web3=web3, lookback_blocks=1000, min_txs=3).scan()

    engine = ScoringEngine()
    results = []

    for addr in candidates:
        items = covalent.get_address_transactions(addr)
        trades: List[Trade] = []
        if items:
            from datetime import datetime
            for it in items:
                # MVP: используем tx_fee + простую эвристику P&L (заглушка)
                # В реальной версии нужно реконструировать свопы и цены
                ts = it.get("block_signed_at_ms")
                if ts:
                    timestamp = int(ts) // 1000
                else:
                    iso = it.get("block_signed_at") or "1970-01-01T00:00:00Z"
                    try:
                        timestamp = int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())
                    except Exception:
                        timestamp = 0
                fee_usd = float(it.get("fees_paid_usd", 0.0) or 0.0)
                pnl = -fee_usd
                trades.append(Trade(tx_hash=str(it.get("tx_hash")), timestamp=timestamp, pnl_usd=pnl))
        metrics = engine.compute_metrics(addr, trades)
        if metrics:
            # Дополняем кратким портфелем/монетами (если доступно)
            portfolio = covalent.get_address_portfolio(addr) or {}
            token_summaries = []
            for item in portfolio.get("items", [])[:5]:
                token_summaries.append({
                    "contract_name": item.get("contract_name"),
                    "contract_ticker_symbol": item.get("contract_ticker_symbol"),
                    "holdings_len": len(item.get("holdings", [])),
                    "quote": item.get("quote"),
                })
            m = metrics.__dict__.copy()
            m["top_tokens"] = token_summaries
            results.append(type(metrics)(**{k: v for k, v in m.items() if k in metrics.__dict__}))

    # Сохраним расширенный JSON с причинами попадания
    extended = []
    for m in results:
        extended.append({
            "address": m.address,
            "score": m.score,
            "roi_30d": m.roi_30d,
            "winrate": m.winrate,
            "max_drawdown": m.max_drawdown,
            "trades": m.trades,
            "reason": "DEX-activity near routers, min_txs>=3; fee-adjusted P&L surrogate",
            "top_tokens": getattr(m, "top_tokens", []),
        })

    results.sort(key=lambda m: m.score, reverse=True)
    top = results[:top_k]

    # JSON
    with open(os.path.join(output_dir, "top_wallets.json"), "w", encoding="utf-8") as f:
        json.dump(extended[:top_k], f, ensure_ascii=False, indent=2)

    # CSV
    with open(os.path.join(output_dir, "top_wallets.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["address", "roi_30d", "winrate", "max_drawdown", "trades", "score"])
        for m in top:
            writer.writerow([m.address, m.roi_30d, m.winrate, m.max_drawdown, m.trades, m.score])

    print(f"Exported {len(top)} wallets to {output_dir}/top_wallets.*")


