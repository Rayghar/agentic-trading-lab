"""Orchestrate Resolver → Tape → Provenance → Judge → Burst / Exits."""

from __future__ import annotations

from agentic_trading_lab.radar.burst import BurstDetector
from agentic_trading_lab.radar.exits import ExitDetector
from agentic_trading_lab.radar.judge import Judge, MockJudge
from agentic_trading_lab.radar.loader import load_sample_fills, load_sample_wallets
from agentic_trading_lab.radar.provenance import ProvenanceFilter
from agentic_trading_lab.radar.resolver import Resolver
from agentic_trading_lab.radar.tape import Tape
from agentic_trading_lab.radar.types import Fill, RadarResult


class RadarPipeline:
    """Offline copy-flow research pipeline over a synthetic tape."""

    def __init__(
        self,
        resolver: Resolver | None = None,
        tape: Tape | None = None,
        provenance: ProvenanceFilter | None = None,
        judge: Judge | None = None,
        burst: BurstDetector | None = None,
        exits: ExitDetector | None = None,
    ) -> None:
        self.resolver = resolver or Resolver()
        self.tape = tape or Tape()
        self.provenance = provenance or ProvenanceFilter(resolver=self.resolver)
        self.judge = judge or MockJudge()
        self.burst = burst or BurstDetector()
        self.exits = exits or ExitDetector()

    def ingest(self, fills: list[Fill]) -> int:
        return self.tape.ingest_batch(fills)

    def run(self, fills: list[Fill] | None = None) -> RadarResult:
        if fills is not None:
            self.ingest(fills)
        raw = self.tape.all_fills()
        tagged = self.provenance.tag(raw)
        scores = self.judge.score_all(tagged)
        bursts = self.burst.detect(tagged, scores)
        exits = self.exits.detect(tagged, scores, bursts=bursts)
        return RadarResult(tagged=tagged, scores=scores, bursts=bursts, exits=exits)

    @classmethod
    def from_sample_data(cls, judge: Judge | None = None) -> RadarPipeline:
        resolver = load_sample_wallets()
        tape = Tape()
        tape.ingest_batch(load_sample_fills())
        return cls(
            resolver=resolver,
            tape=tape,
            provenance=ProvenanceFilter(resolver=resolver),
            judge=judge or MockJudge(),
        )
