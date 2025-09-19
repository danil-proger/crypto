import json
import os

from .datasources import CovalentClient
from .explain import explain_wallets_to_file


def run_explain_top(output_dir: str = "./outputs") -> None:
    os.makedirs(output_dir, exist_ok=True)
    top_path = os.path.join(output_dir, "top_wallets.json")
    if not os.path.exists(top_path):
        raise FileNotFoundError("outputs/top_wallets.json not found. Run discovery first.")
    with open(top_path, "r", encoding="utf-8") as f:
        top = json.load(f)
    addresses = [x["address"] for x in top]

    import os as _os
    key = _os.environ.get("COVALENT_API_KEY")
    if not key:
        raise RuntimeError("COVALENT_API_KEY is required")
    # Ethereum mainnet by default
    client = CovalentClient(api_key=key, chain_id=1)

    out_path = os.path.join(output_dir, "top_wallets_explain.json")
    explain_wallets_to_file(client, addresses, out_path)
    print(f"Saved explanations to {out_path}")


