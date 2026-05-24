"""
email_tagger.checkpoint — Przyrostowy checkpoint i resume.

Zapisuje postęp po każdym batchu, pozwala wznowić po przerwaniu.
Krytyczne dla produkcyjnego użycia — bez tego każdy crash = strata całej pracy.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class Checkpoint:
    """
    Checkpoint dla przyrostowego przetwarzania batchy.

    Zapisuje do pliku JSON:
    - indeks ostatniego przetworzonego wiersza
    - całkowitą liczbę wierszy
    - timestamp i model
    """

    def __init__(self, sciezka: Path) -> None:
        self.sciezka = sciezka
        self._dane: dict[str, Any] = {}

    def wczytaj(self) -> Optional[dict[str, Any]]:
        """Wczytuje checkpoint z pliku. Zwraca None jeśli nie istnieje."""
        if not self.sciezka.exists():
            return None
        try:
            with open(self.sciezka) as f:
                self._dane = json.load(f)
            logger.info("Wczytano checkpoint: %s", self.sciezka)
            return self._dane
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("Nie można wczytać checkpointu: %s", e)
            return None

    def zapisz(self, indeks: int, ogolem: int, **extra) -> None:
        """Zapisuje checkpoint."""
        self._dane = {
            "indeks": indeks,
            "ogolem": ogolem,
            "procent": round(indeks / ogolem * 100, 1) if ogolem > 0 else 0,
            **extra,
        }
        self.sciezka.parent.mkdir(parents=True, exist_ok=True)
        with open(self.sciezka, "w") as f:
            json.dump(self._dane, f, indent=2, ensure_ascii=False)
        logger.info("Checkpoint: %d/%d (%.1f%%)", indeks, ogolem, self._dane["procent"])

    @property
    def ostatni_indeks(self) -> int:
        """Zwraca indeks ostatniego przetworzonego wiersza."""
        return self._dane.get("indeks", -1)

    @property
    def czy_istnieje(self) -> bool:
        return self.sciezka.exists()

    def usun(self) -> None:
        """Usuwa plik checkpointu — po zakończonym runie."""
        if self.sciezka.exists():
            self.sciezka.unlink()
            logger.info("Usunięto checkpoint: %s", self.sciezka)
