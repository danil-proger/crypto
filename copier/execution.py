import logging
from typing import Dict

from web3 import Web3

from .config import ExecutionConfig, TradingConfig
from .erc20 import get_decimals, get_symbol


class ExecutionEngine:
    def __init__(self, web3: Web3, execution_config: ExecutionConfig, trading_config: TradingConfig) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.web3 = web3
        self.config = execution_config
        self.trading = trading_config
        self._symbol_cache: dict[str, str] = {}
        self._decimals_cache: dict[str, int] = {}

    def execute_copy_trade(self, leader_tx: Dict) -> None:
        if self.config.dry_run:
            decoded = leader_tx.get("decoded")
            if decoded:
                token_in = decoded.get("tokenIn")
                token_out = decoded.get("tokenOut")
                amount_in = decoded.get("amountIn") or leader_tx.get("value")

                sym_in = self._get_symbol(token_in) if token_in and token_in.startswith("0x") else "ETH"
                sym_out = self._get_symbol(token_out) if token_out and token_out.startswith("0x") else "ETH"

                scaled_amount_in = self._scale_amount(amount_in)

                self.logger.info(
                    "[DRY-RUN] Would copy %s %s->%s amountIn=%s scaledIn=%s minOut=%s (tx=%s)",
                    decoded.get("protocol"),
                    sym_in or decoded.get("tokenIn"),
                    sym_out or decoded.get("tokenOut"),
                    amount_in,
                    scaled_amount_in,
                    decoded.get("amountOutMin"),
                    leader_tx.get("hash"),
                )
            else:
                self.logger.info(
                    "[DRY-RUN] Would copy tx %s to %s value=%s",
                    leader_tx.get("hash"),
                    leader_tx.get("to"),
                    leader_tx.get("value"),
                )
            return
        # Реальное исполнение: декодирование, расчёт размеров, подготовка calldata и отправка через wallet
        self.logger.warning("Execution not implemented yet for non-dry-run mode")

    def _get_symbol(self, token_address: str) -> str:
        if token_address in self._symbol_cache:
            return self._symbol_cache[token_address]
        symbol = get_symbol(self.web3, token_address) or token_address
        self._symbol_cache[token_address] = symbol
        return symbol

    def _get_decimals(self, token_address: str) -> int:
        if token_address in self._decimals_cache:
            return self._decimals_cache[token_address]
        decimals = get_decimals(self.web3, token_address) or 18
        self._decimals_cache[token_address] = decimals
        return decimals

    def _scale_amount(self, amount_in_wei: int) -> int:
        """Пропорциональное масштабирование по scale_factor (простая версия, без балансов).

        amount_in_wei: количество входного актива в минимальных единицах токена лидера.
        Возвращает количество для нашей сделки (в тех же единицах), округляя вниз.
        """
        try:
            scale = float(self.trading.scale_factor)
        except Exception:
            scale = 1.0
        if scale <= 0:
            scale = 1.0
        return int(int(amount_in_wei) * scale)


