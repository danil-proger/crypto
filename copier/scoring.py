from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Trade:
    tx_hash: str
    timestamp: int
    pnl_usd: float


@dataclass
class WalletMetrics:
    address: str
    roi_30d: float
    winrate: float
    max_drawdown: float
    trades: int
    score: float


class ScoringEngine:
    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)

    def compute_metrics(self, address: str, trades: List[Trade]) -> Optional[WalletMetrics]:
        if not trades:
            return None
        trades_sorted = sorted(trades, key=lambda t: t.timestamp)
        pnl_list = [t.pnl_usd for t in trades_sorted]

        total = sum(pnl_list)
        wins = sum(1 for x in pnl_list if x > 0)
        losses = sum(1 for x in pnl_list if x <= 0)
        winrate = wins / max(1, wins + losses)

        # Простая оценка ROI как суммарный P&L / суммарный абсолютный оборот — суррогат
        # Для MVP используем знаменатель как сумму |pnl| + eps чтобы избежать деления на ноль
        denom = sum(abs(x) for x in pnl_list) + 1e-6
        roi_30d = total / denom

        # Max drawdown по кумулятивной кривой
        cum = 0.0
        peak = 0.0
        max_dd = 0.0
        for x in pnl_list:
            cum += x
            peak = max(peak, cum)
            max_dd = min(max_dd, cum - peak)

        score = 0.5 * roi_30d + 0.3 * winrate + 0.2 * (-max_dd / (abs(total) + 1e-6))

        return WalletMetrics(
            address=address,
            roi_30d=roi_30d,
            winrate=winrate,
            max_drawdown=max_dd,
            trades=len(trades_sorted),
            score=score,
        )


