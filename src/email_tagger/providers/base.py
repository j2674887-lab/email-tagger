"""
email_tagger.providers.base — Abstrakcyjny interfejs providera AI.

Kluczowa abstrakcja: pozwala podmienić OpenAI na lokalny model
lub innego dostawcę bez zmiany logiki pipeline'u.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from email_tagger.models import TagResult
from email_tagger.types import ProviderConfig


class BaseProvider(ABC):
    """
    Abstrakcyjny provider AI.

    Każda implementacja musi:
    - przyjąć ProviderConfig w __init__
    - zaimplementować klasyfikuj(email_data: str) -> TagResult
    - zaimplementować koszt_estymowany(tokeny_input: int, tokeny_output: int) -> float
    """

    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    @abstractmethod
    def klasyfikuj(self, dane_kontaktu: str) -> TagResult:
        """
        Klasyfikuje pojedynczy kontakt na podstawie tekstu z danymi.

        Args:
            dane_kontaktu: Sformatowany tekst z polami kontaktu.

        Returns:
            TagResult — ustrukturyzowany wynik klasyfikacji.
        """
        ...

    @abstractmethod
    def koszt_estymowany(self, tokeny_input: int, tokeny_output: int) -> float:
        """
        Szacuje koszt na podstawie liczby tokenów.

        Args:
            tokeny_input: Liczba tokenów wejściowych (prompt)
            tokeny_output: Liczba tokenów wyjściowych (odpowiedź)

        Returns:
            Koszt w USD.
        """
        ...

    @property
    @abstractmethod
    def nazwa(self) -> str:
        """Nazwa modelu."""
        ...

    @property
    def wspiera_structured_output(self) -> bool:
        """Czy provider wspiera structured outputs."""
        return self.config.supports_structured_output
