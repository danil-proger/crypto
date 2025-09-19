from dataclasses import dataclass
from typing import List, Optional

import yaml


@dataclass
class RpcConfig:
    http_url: str
    ws_url: Optional[str] = None


@dataclass
class TradingConfig:
    scale_factor: float
    max_exposure_per_asset_pct: float
    slippage_tolerance_pct: float


@dataclass
class RiskConfig:
    max_daily_loss_pct: float
    circuit_breaker_enabled: bool


@dataclass
class ExecutionConfig:
    dry_run: bool = True


@dataclass
class AppConfig:
    rpc: RpcConfig
    mode: str
    poll_interval_seconds: int
    leaders: List[str]
    trading: TradingConfig
    risk: RiskConfig
    execution: ExecutionConfig


def load_config(path: str) -> AppConfig:
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    rpc = RpcConfig(**raw["rpc"])  # type: ignore[arg-type]
    trading = TradingConfig(**raw["trading"])  # type: ignore[arg-type]
    risk = RiskConfig(**raw["risk"])  # type: ignore[arg-type]
    execution = ExecutionConfig(**raw.get("execution", {}))  # type: ignore[arg-type]

    return AppConfig(
        rpc=rpc,
        mode=raw.get("mode", "confirmed"),
        poll_interval_seconds=int(raw.get("poll_interval_seconds", 6)),
        leaders=[addr.lower() for addr in raw.get("leaders", [])],
        trading=trading,
        risk=risk,
        execution=execution,
    )


