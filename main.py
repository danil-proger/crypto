import logging
import os
import time

from copier.config import load_config
from copier.web3_provider import create_web3_http
from copier.leader_tracker import ConfirmedLeaderTracker
from copier.risk import RiskManager
from copier.execution import ExecutionEngine


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def main() -> None:
    setup_logging()
    logger = logging.getLogger("main")

    config_path = os.environ.get("CONFIG_PATH", os.path.join(os.getcwd(), "config.yaml"))
    app_config = load_config(config_path)

    web3 = create_web3_http(app_config.rpc)
    logger.info("Connected to RPC, chainId=%s", web3.eth.chain_id)

    tracker = ConfirmedLeaderTracker(
        web3=web3,
        leader_addresses=app_config.leaders,
        poll_interval_seconds=app_config.poll_interval_seconds,
    )
    risk_manager = RiskManager(trading_config=app_config.trading, risk_config=app_config.risk)
    execution_engine = ExecutionEngine(
        web3=web3,
        execution_config=app_config.execution,
        trading_config=app_config.trading,
    )

    logger.info("Starting confirmed-mode loop. Leaders=%d", len(app_config.leaders))
    while True:
        try:
            candidate_txs = tracker.poll_once()
            for candidate in candidate_txs:
                if not risk_manager.is_trade_allowed(candidate):
                    logger.info("Trade blocked by risk manager: tx=%s", candidate.get("hash"))
                    continue
                execution_engine.execute_copy_trade(candidate)
        except Exception as exc:  # pragma: no cover - runtime guard
            logger.exception("Unhandled error in main loop: %s", exc)
        finally:
            time.sleep(app_config.poll_interval_seconds)


if __name__ == "__main__":
    main()


