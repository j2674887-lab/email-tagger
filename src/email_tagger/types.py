"""
email_tagger.types — Typy pomocnicze i aliasy.

Oddzielone od models.py żeby uniknąć circular imports przy type hints.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional

# Profile prywatności — kluczowa warstwa bezpieczeństwa
PrivacyProfile = Literal["strict-local", "cloud-minimized", "enterprise"]

# Status przetwarzania
ProcessingStatus = Literal["pending", "processing", "done", "error", "skipped"]


@dataclass(frozen=True)
class ArtifactPaths:
    """Ścieżki do artefaktów generowanych podczas runa."""

    output_csv: Path
    run_report: Path
    errors_csv: Path
    checkpoint: Path
    metrics_json: Path


@dataclass(frozen=True)
class CostEstimate:
    """Estymacja kosztów przed właściwym runem."""

    total_records: int
    estimated_input_tokens: int
    estimated_output_tokens: int
    estimated_cost_usd: float
    model: str
    price_per_1m_input: float
    price_per_1m_output: float
    batch_size: int
    estimated_batches: int


@dataclass(frozen=True)
class ProviderConfig:
    """Konfiguracja providera AI."""

    name: str
    model: str
    api_key_env: str = "OPENAI_API_KEY"
    base_url: Optional[str] = None
    max_retries: int = 3
    timeout_seconds: int = 30
    max_tokens: int = 300
    temperature: float = 0.1
    supports_structured_output: bool = True
