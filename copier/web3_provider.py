from web3 import Web3

from .config import RpcConfig


def create_web3_http(rpc_config: RpcConfig) -> Web3:
    candidates = [
        rpc_config.http_url,
        # Fallback public RPCs (best-effort)
        "https://eth.llamarpc.com",
        "https://rpc.ankr.com/eth",
        "https://ethereum.publicnode.com",
        "https://cloudflare-eth.com",
    ]
    last_error: Exception | None = None
    for url in candidates:
        if not url:
            continue
        try:
            web3 = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 30}))
            if web3.is_connected():  # type: ignore[attr-defined]
                return web3
        except Exception as exc:  # pragma: no cover
            last_error = exc
            continue
    raise RuntimeError(f"Failed to connect to HTTP RPC provider; last_error={last_error}")


