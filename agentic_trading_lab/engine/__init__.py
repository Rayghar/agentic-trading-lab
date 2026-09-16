"""Backtest engine, metrics, paper-trading, and paper-live simulation."""

from agentic_trading_lab.engine.account import (
    DEFAULT_FX_ACCOUNT_PATH,
    DEFAULT_FX_SYMBOLS,
    PaperAccount,
    StrategyParams,
    default_account_path,
    default_fx_account_path,
    load_account,
    new_account,
    save_account,
)
from agentic_trading_lab.engine.backtest import BacktestEngine, run_backtest
from agentic_trading_lab.engine.live_paper import (
    PAPER_BANNER,
    PaperLiveResult,
    PaperLiveSession,
    RiskCappedAgent,
    RiskGuard,
    RiskLimits,
)
from agentic_trading_lab.engine.metrics import compute_metrics
from agentic_trading_lab.engine.paper import PaperBroker

__all__ = [
    "BacktestEngine",
    "run_backtest",
    "compute_metrics",
    "PaperBroker",
    "PAPER_BANNER",
    "PaperLiveResult",
    "PaperLiveSession",
    "RiskCappedAgent",
    "RiskGuard",
    "RiskLimits",
    "PaperAccount",
    "StrategyParams",
    "DEFAULT_FX_ACCOUNT_PATH",
    "DEFAULT_FX_SYMBOLS",
    "default_account_path",
    "default_fx_account_path",
    "load_account",
    "new_account",
    "save_account",
]
