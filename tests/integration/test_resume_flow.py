"""
Testy integracyjne — resume flow z checkpointem.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from email_tagger.checkpoint import Checkpoint


class TestResumeFlow:
    """Symuluje flow: run → przerwanie → resume."""

    def test_checkpoint_jest_zapisywany_co_batch(self, tmp_path: Path):
        """Symuluje zapis checkpointu po każdym batchu."""
        cp = Checkpoint(tmp_path / "checkpoint.json")
        for idx in range(0, 100, 10):
            cp.zapisz(idx, 100, model="test", batch_size=10)

        dane = cp.wczytaj()
        assert dane["indeks"] == 90  # ostatni checkpoint

    def test_resume_od_ostatniego_checkpointu(self, tmp_path: Path):
        """Symuluje wznowienie od checkpointu."""
        cp = Checkpoint(tmp_path / "checkpoint.json")
        cp.zapisz(45, 100, model="test")

        dane = cp.wczytaj()
        start = dane["indeks"] + 1  # +1 bo 0-45 zrobione
        assert start == 46

    def test_brak_checkpointu_to_start_od_0(self, tmp_path: Path):
        """Bez checkpointu start od początku."""
        cp = Checkpoint(tmp_path / "checkpoint.json")
        assert not cp.czy_istnieje
        start = cp.ostatni_indeks + 1
        assert start == 0  # -1 + 1 = 0

    def test_wiele_checkpointow(self, tmp_path: Path):
        """Zapis wielu checkpointów — ostatni wygrywa."""
        cp = Checkpoint(tmp_path / "checkpoint.json")
        for i in [10, 20, 30, 45, 99]:
            cp.zapisz(i, 100)

        dane = cp.wczytaj()
        assert dane["indeks"] == 99
