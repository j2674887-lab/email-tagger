"""
email_tagger.io.readers — Wczytywanie danych wejściowych.
"""

from __future__ import annotations

import csv
import logging
from pathlib import Path
from typing import Any, Optional

import pandas as pd

logger = logging.getLogger(__name__)

# Oczekiwane kolumny — walidacja wejścia
OCZEKIWANE_KOLUMNY = {
    "email",
    "first_name", "last_name", "name",
    "company", "position", "title",
    "industry", "notes", "message",
    "website", "linkedin",
    "city", "country", "phone",
}


def wczytaj_csv(sciezka: Path) -> tuple[pd.DataFrame, list[str]]:
    """
    Wczytuje plik CSV i zwraca (DataFrame, ostrzeżenia).

    Args:
        sciezka: Ścieżka do pliku CSV.

    Returns:
        DataFrame z danymi i lista ostrzeżeń.
    """
    if not sciezka.exists():
        raise FileNotFoundError(f"Plik nie istnieje: {sciezka}")

    ostrzezenia: list[str] = []

    try:
        df = pd.read_csv(
            sciezka,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8",
        )
    except UnicodeDecodeError:
        logger.info("UTF-8 failed, trying cp1250...")
        df = pd.read_csv(
            sciezka,
            dtype=str,
            keep_default_na=False,
            encoding="cp1250",
        )

    if df.empty:
        raise ValueError("Plik CSV jest pusty")

    # Normalizacja nazw kolumn
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Walidacja emaila
    if "email" not in df.columns:
        # Szukamy alternatyw
        for alt in ["e-mail", "mail", "email_address", "adres_email"]:
            if alt in df.columns:
                df.rename(columns={alt: "email"}, inplace=True)
                break
        else:
            raise ValueError(
                "Brak kolumny 'email' w CSV. "
                "Dostępne kolumny: " + ", ".join(df.columns.tolist())
            )

    # Ostrzeżenia o brakujących, ale opcjonalnych kolumnach
    brakujace = OCZEKIWANE_KOLUMNY - set(df.columns)
    if brakujace:
        ostrzezenia.append(
            f"Brak opcjonalnych kolumn: {', '.join(sorted(brakujace))}"
        )

    # Filtrowanie pustych emaili
    przed = len(df)
    df = df[df["email"].str.strip() != ""].copy()
    po = len(df)
    if po < przed:
        ostrzezenia.append(f"Usunięto {przed - po} wierszy z pustym emailem")

    logger.info("Wczytano %d kontaktów z %s", len(df), sciezka)
    return df, ostrzezenia
