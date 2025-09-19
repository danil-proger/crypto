import logging
from typing import Dict

from .config import RiskConfig, TradingConfig


class RiskManager:
    def __init__(self, trading_config: TradingConfig, risk_config: RiskConfig) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.trading = trading_config
        self.risk = risk_config
        self._circuit_breaker = False

    def is_trade_allowed(self, candidate_tx: Dict) -> bool:
        if self._circuit_breaker and self.risk.circuit_breaker_enabled:
            self.logger.warning("Circuit breaker active; blocking trade")
            return False
        # MVP: простая валидация на существование decoded и минимальный объём (если доступен)
        decoded = candidate_tx.get("decoded")
        if not decoded:
            return False
        amount_in = decoded.get("amountIn") or candidate_tx.get("value") or 0
        if isinstance(amount_in, int) and amount_in <= 0:
            return False
        return True

    def trigger_circuit_breaker(self) -> None:
        if self.risk.circuit_breaker_enabled:
            self._circuit_breaker = True
            self.logger.error("Circuit breaker engaged")


