from typing import Any, Dict, List, Optional

from web3 import Web3


def _selector(signature: str, web3: Web3) -> str:
    return web3.keccak(text=signature).hex()[:10]


def _hex_to_bytes(data_hex: str) -> bytes:
    if data_hex.startswith("0x"):
        data_hex = data_hex[2:]
    return bytes.fromhex(data_hex)


def decode_uniswap_swap(web3: Web3, to_address: Optional[str], input_data: str) -> Optional[Dict[str, Any]]:
    """Пытается распознать swap вызовы Uniswap V2/V3 и вернуть нормализованный словарь.

    Возвращает None, если метод не распознан.
    """
    if not input_data or input_data == "0x":
        return None

    selector = input_data[:10]
    data_bytes = _hex_to_bytes(input_data[10:])

    # --- Uniswap V2 ---
    v2_methods: List[Dict[str, Any]] = [
        {
            "name": "swapExactTokensForTokens",
            "signature": "swapExactTokensForTokens(uint256,uint256,address[],address,uint256)",
            "types": ["uint256", "uint256", "address[]", "address", "uint256"],
        },
        {
            "name": "swapExactETHForTokens",
            "signature": "swapExactETHForTokens(uint256,address[],address,uint256)",
            "types": ["uint256", "address[]", "address", "uint256"],
        },
        {
            "name": "swapExactTokensForETH",
            "signature": "swapExactTokensForETH(uint256,uint256,address[],address,uint256)",
            "types": ["uint256", "uint256", "address[]", "address", "uint256"],
        },
    ]

    for m in v2_methods:
        if selector == _selector(m["signature"], web3):
            decoded = web3.codec.decode(m["types"], data_bytes)
            # Нормализация
            if m["name"] == "swapExactTokensForTokens":
                amount_in, amount_out_min, path, recipient, deadline = decoded
                token_in = path[0]
                token_out = path[-1]
                return {
                    "protocol": "uniswap_v2",
                    "method": m["name"],
                    "tokenIn": token_in,
                    "tokenOut": token_out,
                    "amountIn": int(amount_in),
                    "amountOutMin": int(amount_out_min),
                    "path": [addr for addr in path],
                    "recipient": recipient,
                    "deadline": int(deadline),
                }
            if m["name"] == "swapExactETHForTokens":
                amount_out_min, path, recipient, deadline = decoded
                token_in = "0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE"  # псевдо-адрес ETH
                token_out = path[-1]
                return {
                    "protocol": "uniswap_v2",
                    "method": m["name"],
                    "tokenIn": token_in,
                    "tokenOut": token_out,
                    "amountIn": None,  # определяется по value транзакции
                    "amountOutMin": int(amount_out_min),
                    "path": [addr for addr in path],
                    "recipient": recipient,
                    "deadline": int(deadline),
                }
            if m["name"] == "swapExactTokensForETH":
                amount_in, amount_out_min, path, recipient, deadline = decoded
                token_in = path[0]
                token_out = "0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE"
                return {
                    "protocol": "uniswap_v2",
                    "method": m["name"],
                    "tokenIn": token_in,
                    "tokenOut": token_out,
                    "amountIn": int(amount_in),
                    "amountOutMin": int(amount_out_min),
                    "path": [addr for addr in path],
                    "recipient": recipient,
                    "deadline": int(deadline),
                }

    # --- Uniswap V3 ---
    v3_methods: List[Dict[str, Any]] = [
        {
            "name": "exactInputSingle",
            "signature": "exactInputSingle((address,address,uint24,address,uint256,uint256,uint256,uint160))",
            "types": [
                "(address,address,uint24,address,uint256,uint256,uint256,uint160)",
            ],
        },
        # Можно добавить exactInput(bytes), exactOutputSingle и т.п.
    ]

    for m in v3_methods:
        if selector == _selector(m["signature"], web3):
            (params,) = web3.codec.decode(m["types"], data_bytes)
            token_in, token_out, fee, recipient, deadline, amount_in, amount_out_min, _sqrt_limit = params
            return {
                "protocol": "uniswap_v3",
                "method": m["name"],
                "tokenIn": token_in,
                "tokenOut": token_out,
                "fee": int(fee),
                "recipient": recipient,
                "deadline": int(deadline),
                "amountIn": int(amount_in),
                "amountOutMin": int(amount_out_min),
            }

    return None


