"""Wallet Radar — offline copy-trading *signal simulation* for the lab.

Paper/research framing only. Synthetic wallets and fills; no live chain RPC,
no memecoin sniping, no execution advice.
"""

from agentic_trading_lab.radar.burst import BurstDetector
from agentic_trading_lab.radar.exits import ExitDetector
from agentic_trading_lab.radar.judge import Judge, MockJudge, ReasoningJudge
from agentic_trading_lab.radar.loader import load_sample_fills, load_sample_wallets
from agentic_trading_lab.radar.pipeline import RadarPipeline
from agentic_trading_lab.radar.provenance import ProvenanceFilter
from agentic_trading_lab.radar.resolver import Resolver
from agentic_trading_lab.radar.tape import FakeChain, Tape
from agentic_trading_lab.radar.types import (
    BurstAlert,
    ExitAlert,
    Fill,
    FillTag,
    RadarResult,
    TaggedFill,
    WalletProfile,
    WalletScore,
)

__all__ = [
    "BurstAlert",
    "BurstDetector",
    "ExitAlert",
    "ExitDetector",
    "FakeChain",
    "Fill",
    "FillTag",
    "Judge",
    "MockJudge",
    "ProvenanceFilter",
    "RadarPipeline",
    "RadarResult",
    "ReasoningJudge",
    "Resolver",
    "TaggedFill",
    "Tape",
    "WalletProfile",
    "WalletScore",
    "load_sample_fills",
    "load_sample_wallets",
]
