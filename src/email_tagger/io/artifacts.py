"""
email_tagger.io.artifacts — Zarządzanie artefaktami runa.

Generuje wszystkie pliki wyjściowe: CSV z tagami, raport JSON, błędy CSV,
metryki. To co klient dostaje po zakończeniu.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from email_tagger.io.writers import zapisz_blendy_csv, zapisz_csv, zapisz_json
from email_tagger.metrics import RunMetrics
from email_tagger.types import ArtifactPaths


def generuj_artefakty(
    df: pd.DataFrame,
    bledy: list[dict],
    metrics: RunMetrics,
    sciezki: ArtifactPaths,
) -> None:
    """
    Generuje wszystkie artefakty z runa.

    Args:
        df: DataFrame z otagowanymi kontaktami.
        bledy: Lista błędów (email, blad).
        metrics: Metryki runa.
        sciezki: Ścieżki do artefaktów.
    """
    # 1. Główny CSV z tagami
    zapisz_csv(df, sciezki.output_csv)

    # 2. Błędy
    zapisz_blendy_csv(bledy, sciezki.errors_csv)

    # 3. Raport JSON
    zapisz_json(metrics.do_raportu(), sciezki.run_report)
