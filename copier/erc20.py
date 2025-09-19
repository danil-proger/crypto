from typing import Optional

from web3 import Web3
from web3.exceptions import BadFunctionCallOutput


ERC20_ABI = [
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "payable": False,
        "stateMutability": "view",
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "symbol",
        "outputs": [{"name": "", "type": "string"}],
        "payable": False,
        "stateMutability": "view",
        "type": "function",
    },
]


def get_decimals(web3: Web3, token_address: str) -> Optional[int]:
    try:
        contract = web3.eth.contract(address=Web3.to_checksum_address(token_address), abi=ERC20_ABI)
        return int(contract.functions.decimals().call())
    except Exception:
        return None


def get_symbol(web3: Web3, token_address: str) -> Optional[str]:
    try:
        contract = web3.eth.contract(address=Web3.to_checksum_address(token_address), abi=ERC20_ABI)
        symbol = contract.functions.symbol().call()
        if isinstance(symbol, bytes):
            try:
                return symbol.decode("utf-8").rstrip("\x00")
            except Exception:
                return None
        return str(symbol)
    except BadFunctionCallOutput:
        return None
    except Exception:
        return None


