"""
Testy jednostkowe dla checkpoint, cache i cost estimator.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from email_tagger.cache import ClassificationCache
from email_tagger.checkpoint import Checkpoint
from email_tagger.cost_estimator import oszacuj_koszt, szacuj_tokeny
from email_tagger.types import ProviderConfig


# =========================================================================
# Testy checkpoint
# =========================================================================

class TestCheckpoint:
    def test_zapis_i_wczytaj(self, tmp_path: Path):
        cp = Checkpoint(tmp_path / "test.json")
        cp.zapisz(50, 100, model="test")
        assert cp.czy_istnieje

        dane = cp.wczytaj()
        assert dane is not None
        assert dane["indeks"] == 50
        assert dane["ogolem"] == 100

    def test_brak_checkpointu(self, tmp_path: Path):
        cp = Checkpoint(tmp_path / "nie-istnieje.json")
        assert not cp.czy_istnieje
        assert cp.wczytaj() is None

    def test_ostatni_indeks(self, tmp_path: Path):
        cp = Checkpoint(tmp_path / "test.json")
        assert cp.ostatni_indeks == -1  # przed zapisem
        cp.zapisz(10, 100)
        assert cp.ostatni_indeks == 10

    def test_usun(self, tmp_path: Path):
        cp = Checkpoint(tmp_path / "test.json")
        cp.zapisz(5, 100)
        assert cp.czy_istnieje
        cp.usun()
        assert not cp.czy_istnieje

    def test_procent_w_checkpointie(self, tmp_path: Path):
        cp = Checkpoint(tmp_path / "test.json")
        cp.zapisz(25, 100)
        dane = cp.wczytaj()
        assert dane["procent"] == 25.0


# =========================================================================
# Testy cache
# =========================================================================

class TestClassificationCache:
    def test_zapis_i_pobierz(self, tmp_path: Path):
        cache = ClassificationCache(tmp_path / "cache.db")
        payload = {"company": "Acme", "position": "CEO"}

        # Cache MISS
        wynik = cache.pobierz(payload)
        assert wynik is None

        # Cache HIT
        cache.zapisz(payload, {"branza": "saas", "rola": "founder"})
        wynik = cache.pobierz(payload)
        assert wynik is not None
        assert wynik["branza"] == "saas"

    def test_ten_sam_klucz_dla_tych_samych_danych(self):
        cache = ClassificationCache()
        p1 = {"company": "Acme", "position": "CEO"}
        p2 = {"position": "CEO", "company": "Acme"}  # różna kolejność
        assert cache.klucz(p1) == cache.klucz(p2)

    def test_inny_klucz_dla_innych_danych(self):
        cache = ClassificationCache()
        k1 = cache.klucz({"company": "Acme"})
        k2 = cache.klucz({"company": "Other"})
        assert k1 != k2

    def test_statystyki(self, tmp_path: Path):
        cache = ClassificationCache(tmp_path / "cache.db")
        cache.zapisz({"x": "1"}, {"y": "2"})
        stats = cache.statystyki()
        assert stats["wpisy"] >= 1
        assert "cache.db" in stats["sciezka"]


# =========================================================================
# Testy cost estimator
# =========================================================================

class MockProvider:
    """Mock providera dla testów kosztów."""
    def __init__(self, nazwa="test", koszt_input=0.15e-6, koszt_output=0.60e-6):
        self._nazwa = nazwa
        self.koszt_input = koszt_input
        self.koszt_output = koszt_output

    @property
    def nazwa(self):
        return self._nazwa

    def koszt_estymowany(self, tokeny_input, tokeny_output):
        return (tokeny_input * self.koszt_input) + (tokeny_output * self.koszt_output)


class TestSzacowanieTokenow:
    def test_pusty_tekst_to_1_token(self):
        assert szacuj_tokeny("") == 1

    def test_10_znakow_to_4_tokeny(self):
        assert szacuj_tokeny("a" * 10) == 4

    def test_100_znakow_to_35_tokenow(self):
        assert szacuj_tokeny("a" * 100) == 35


class TestSzacowanieKosztu:
    def test_niska_liczba_kontaktow(self):
        provider = MockProvider()
        est = oszacuj_koszt(provider, liczba_kontaktow=10, batch_size=10)
        assert est.total_records == 10
        assert est.estimated_batches == 1
        assert est.estimated_cost_usd > 0

    def test_wieksza_liczba_kontaktow(self):
        provider = MockProvider()
        est = oszacuj_koszt(provider, liczba_kontaktow=1000, batch_size=20)
        assert est.estimated_batches == 50
        assert est.estimated_cost_usd > 0

    def test_lokalny_provider_ma_zero_kosztu(self):
        provider = MockProvider(koszt_input=0, koszt_output=0)
        est = oszacuj_koszt(provider, liczba_kontaktow=1000)
        assert est.estimated_cost_usd == 0.0

    def test_estymacja_zwraca_wszystkie_pola(self):
        provider = MockProvider()
        est = oszacuj_koszt(provider, 500, batch_size=25)
        assert est.total_records == 500
        assert est.batch_size == 25
        assert est.estimated_batches == 20
        assert est.model == "test"
        assert isinstance(est.estimated_input_tokens, int)
        assert isinstance(est.estimated_output_tokens, int)
