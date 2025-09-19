import json
import os

from .datasources import CovalentClient
from .wallet_trades import analyze_wallet_swaps


def run_wallet_report(address: str, output_dir: str = "./outputs") -> None:
    os.makedirs(output_dir, exist_ok=True)
    key = os.environ.get("COVALENT_API_KEY")
    if not key:
        raise RuntimeError("COVALENT_API_KEY is required")
    covalent = CovalentClient(api_key=key, chain_id=1)
    swaps = analyze_wallet_swaps(covalent, address)
    out_path = os.path.join(output_dir, f"wallet_report_{address.lower()}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump([s.__dict__ for s in swaps], f, ensure_ascii=False, indent=2)
    print(f"Saved wallet report to {out_path}")


