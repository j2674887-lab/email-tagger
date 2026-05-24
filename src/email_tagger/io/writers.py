"""
email_tagger.io.writers — Zapis wyników do CSV i artefaktów.
"""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from email_tagger.models import RunReport

logger = logging.getLogger(__name__)


def zapisz_csv(
    df: pd.DataFrame,
    sciezka: Path,
    kolumny_wynikowe: Optional[list[str]] = None,
) -> None:
    """
    Zapisuje DataFrame do CSV z wszystkimi kolumnami.

    Args:
        df: DataFrame z danymi i tagami.
        sciezka: Ścieżka wyjściowa.
        kolumny_wynikowe: Lista kolumn z tagami do dodania na końcu.
    """
    sciezka.parent.mkdir(parents=True, exist_ok=True)

    if kolumny_wynikowe is None:
        kolumny_wynikowe = ["tag_branza", "tag_rola", "tag_intencja", "tag_pewnosc"]

    # Sortowanie kolumn: oryginalne + wynikowe na końcu
    kols_oryginalne = [c for c in df.columns if c not in kolumny_wynikowe]
    kols_finalne = kols_oryginalne + [c for c in kolumny_wynikowe if c in df.columns]

    df[kols_finalne].to_csv(
        sciezka,
        index=False,
        quoting=csv.QUOTE_ALL,
        encoding="utf-8",
    )
    logger.info("Zapisano CSV: %s (%d wierszy)", sciezka, len(df))


def zapisz_blendy_csv(
    bledy: list[dict[str, Any]],
    sciezka: Path,
) -> None:
    """Zapisuje listę błędów do CSV."""
    if not bledy:
        # Pusty plik z nagłówkiem
        sciezka.parent.mkdir(parents=True, exist_ok=True)
        with open(sciezka, "w") as f:
            f.write("email,blad\n")
        return

    df = pd.DataFrame(bledy)
    df.to_csv(sciezka, index=False, quoting=csv.QUOTE_ALL, encoding="utf-8")
    logger.info("Zapisano błędy: %s (%d wierszy)", sciezka, len(df))


def zapisz_json(dane: dict[str, Any], sciezka: Path) -> None:
    """Zapisuje słownik do pliku JSON."""
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    with open(sciezka, "w") as f:
        json.dump(dane, f, indent=2, ensure_ascii=False)
    logger.info("Zapisano JSON: %s", sciezka)
