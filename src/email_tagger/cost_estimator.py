"""
email_tagger.cost_estimator — Szacowanie kosztów API przed runem.

Pozwala użytkownikowi przewidzieć koszt zanim wyda pieniądze.
"""

from __future__ import annotations

import math
from typing import Optional

from email_tagger.providers.base import BaseProvider
from email_tagger.types import CostEstimate


# Szacunkowa liczba tokenów na znak dla różnych modeli
_TOKENY_NA_ZNAK = 0.35  # ~3.5 znaka na token


def szacuj_tokeny(tekst: str) -> int:
    """Szybkie oszacowanie liczby tokenów z tekstu."""
    return max(1, math.ceil(len(tekst) * _TOKENY_NA_ZNAK))


def oszacuj_koszt(
    provider: BaseProvider,
    liczba_kontaktow: int,
    batch_size: int = 10,
    srednia_dlugosc_kontaktu: int = 300,
) -> CostEstimate:
    """
    Szacuje koszt przetworzenia N kontaktów.

    Args:
        provider: Provider AI do kalkulacji.
        liczba_kontaktow: Całkowita liczba kontaktów.
        batch_size: Rozmiar batcha.
        srednia_dlugosc_kontaktu: Średnia liczba znaków na kontakt.

    Returns:
        CostEstimate z estymacją kosztów.
    """
    # Tokeny na prompt systemowy (~200 tokenów)
    tokeny_system = 200

    # Tokeny na dane kontaktów
    tokeny_kontakt = szacuj_tokeny("a" * srednia_dlugosc_kontaktu)

    # Tokeny wejściowe: prompt system + dane kontaktów
    # Prompt systemowy jest współdzielony, więc jego koszt rozkłada się na batch
    input_per_kontakt = tokeny_kontakt + (tokeny_system / batch_size)
    total_input = int(input_per_kontakt * liczba_kontaktow)

    # Tokeny wyjściowe: ~50 tokenów na odpowiedź (JSON z tagami)
    total_output = 50 * liczba_kontaktow

    koszt = provider.koszt_estymowany(total_input, total_output)

    return CostEstimate(
        total_records=liczba_kontaktow,
        estimated_input_tokens=total_input,
        estimated_output_tokens=total_output,
        estimated_cost_usd=round(koszt, 6),
        model=provider.nazwa,
        price_per_1m_input=round(provider.koszt_estymowany(1_000_000, 0), 6),
        price_per_1m_output=round(provider.koszt_estymowany(0, 1_000_000), 6),
        batch_size=batch_size,
        estimated_batches=math.ceil(liczba_kontaktow / batch_size),
    )
