import json
import os
from typing import List

from .datasources import CovalentClient
from .token_pnl import compute_token_level_pnl


def run_token_pnl_for_top(output_dir: str = "./outputs", window_days: int = 30) -> None:
    os.makedirs(output_dir, exist_ok=True)
    top_path = os.path.join(output_dir, "top_wallets.json")
    if not os.path.exists(top_path):
        raise FileNotFoundError("outputs/top_wallets.json not found. Run discovery first.")
    with open(top_path, "r", encoding="utf-8") as f:
        top = json.load(f)
    addresses: List[str] = [x["address"] for x in top]

    key = os.environ.get("COVALENT_API_KEY")
    if not key:
        raise RuntimeError("COVALENT_API_KEY is required")
    covalent = CovalentClient(api_key=key, chain_id=1)

    window_seconds = window_days * 24 * 3600
    results = [compute_token_level_pnl(covalent, addr, window_seconds=window_seconds) for addr in addresses]

    out_path = os.path.join(output_dir, "top_wallets_token_pnl.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"Saved token-level PnL to {out_path}")


