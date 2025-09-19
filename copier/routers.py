from typing import Set


def get_known_router_addresses(chain_id: int) -> Set[str]:
    """Возвращает набор известных адресов DEX-роутеров для сети chain_id.

    Адреса в формате lowercase без чексума.
    """
    chain_map = {
        # Ethereum Mainnet
        1: {
            # Uniswap V2 Router
            "0x7a250d5630b4cf539739df2c5dacab4c659f2488d",
            # Uniswap V3 SwapRouter
            "0xe592427a0aece92de3edee1f18e0157c05861564",
            # Uniswap V3 SwapRouter02
            "0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45",
            # SushiSwap Router (V2)
            "0xd9e1ce17f2641f24ae83637ab66a2cca9c378b9f",
        },
        # Add more networks as needed
        # 56: {...}, 42161: {...}, 10: {...}
    }
    return set(addr.lower() for addr in chain_map.get(chain_id, set()))


