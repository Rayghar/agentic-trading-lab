"""Agentic Trading Lab — offline playground for LLM-style trading agents."""

from agentic_trading_lab.types import Bar, Decision, MarketData, Side, Snapshot, Trade
from agentic_trading_lab.agents.base import TradingAgent
from agentic_trading_lab.agents.ma_crossover import MovingAverageCrossoverAgent
from agentic_trading_lab.agents.mock_llm import MockLLMAgent
from agentic_trading_lab.agents.copy_flow import CopyFlowAgent

__version__ = "0.3.0"

__all__ = [
    "Bar",
    "Decision",
    "MarketData",
    "Side",
    "Snapshot",
    "Trade",
    "TradingAgent",
    "MovingAverageCrossoverAgent",
    "MockLLMAgent",
    "CopyFlowAgent",
]
