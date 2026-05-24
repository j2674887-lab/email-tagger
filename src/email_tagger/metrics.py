"""
email_tagger.metrics — Metryki i statystyki runa.

Zbiera dane o wydajności, kosztach, rozkładzie tagów.
To co odróżnia produkt od skryptu — dane do raportów i debugowania.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class RunMetrics:
    """Zbiera metryki podczas przetwarzania."""

    # Liczniki
    total_records: int = 0
    processed: int = 0
    errors: int = 0
    skipped: int = 0
    cache_hits: int = 0
    api_calls: int = 0

    # Koszty
    total_cost_usd: float = 0.0
    estimated_tokens_input: int = 0
    estimated_tokens_output: int = 0

    # Czas
    start_time: float = 0.0
    end_time: float = 0.0
    api_time_ms: float = 0.0

    # Dystrybucja tagów
    branze: Counter = field(default_factory=Counter)
    role: Counter = field(default_factory=Counter)
    intencje: Counter = field(default_factory=Counter)

    # Metadane
    model: str = ""
    privacy_profile: str = ""

    def rozpocznij(self) -> None:
        """Rozpocznij pomiar czasu."""
        self.start_time = time.time()

    def zakoncz(self) -> None:
        """Zakończ pomiar czasu."""
        self.end_time = time.time()

    @property
    def duration_seconds(self) -> float:
        if self.start_time and self.end_time:
            return round(self.end_time - self.start_time, 2)
        return 0.0

    def dodaj_wynik(
        self,
        tagi: dict[str, Any],
        koszt: float = 0.0,
        cache_hit: bool = False,
    ) -> None:
        """Dodaje pojedynczy wynik do metryk."""
        self.processed += 1
        self.total_cost_usd += koszt
        if cache_hit:
            self.cache_hits += 1
        else:
            self.api_calls += 1

        self.branze[tagi.get("tag_branza", "nieznane")] += 1
        self.role[tagi.get("tag_rola", "nieznane")] += 1
        self.intencje[tagi.get("tag_intencja", "nieznane")] += 1

    def dodaj_blad(self) -> None:
        self.errors += 1

    def do_raportu(self) -> dict[str, Any]:
        """Zwraca słownik gotowy do zapisu JSON."""
        return {
            "total_records": self.total_records,
            "processed": self.processed,
            "errors": self.errors,
            "skipped": self.skipped,
            "cache_hits": self.cache_hits,
            "api_calls": self.api_calls,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "estimated_tokens_input": self.estimated_tokens_input,
            "estimated_tokens_output": self.estimated_tokens_output,
            "duration_seconds": self.duration_seconds,
            "api_time_ms": round(self.api_time_ms, 2),
            "model": self.model,
            "privacy_profile": self.privacy_profile,
            "tag_distribution": {
                "branze": dict(self.branze.most_common(10)),
                "role": dict(self.role.most_common(10)),
                "intencje": dict(self.intencje.most_common(10)),
            },
        }


def zapisz_raport(metrics: RunMetrics, sciezka: Path) -> None:
    """Zapisuje raport do pliku JSON."""
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    with open(sciezka, "w") as f:
        json.dump(metrics.do_raportu(), f, indent=2, ensure_ascii=False)
