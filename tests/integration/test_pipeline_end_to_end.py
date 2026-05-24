"""
Testy integracyjne — pełny pipeline z mockowanym API OpenAI.

Używa mocków zamiast prawdziwych wywołań API.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from email_tagger.classifiers.contact_classifier import ContactClassifier
from email_tagger.metrics import RunMetrics
from email_tagger.privacy.payload_builder import zbuduj_payload
from email_tagger.providers.base import BaseProvider
from email_tagger.types import ProviderConfig, PrivacyProfile


class MockOpenAIProvider(BaseProvider):
    """Mock providera zwracający znane wyniki — nie wywołuje prawdziwego API."""

    def __init__(self) -> None:
        config = ProviderConfig(
            name="mock",
            model="mock-model",
            api_key_env="",
            supports_structured_output=True,
        )
        super().__init__(config)
        self.call_count = 0

    @property
    def nazwa(self) -> str:
        return "mock"

    def klasyfikuj(self, dane_kontaktu: str) -> MagicMock:
        self.call_count += 1
        from email_tagger.models import TagResult
        # Zwraca różne wyniki w zależności od treści
        if "Acme" in dane_kontaktu:
            return TagResult(branza="saas", rola="founder", intencja="potencjalny_klient", pewnosc=0.9)
        if "SoftDev" in dane_kontaktu:
            return TagResult(branza="it_tech", rola="c_level", intencja="partner", pewnosc=0.85)
        if "BioHealth" in dane_kontaktu:
            return TagResult(branza="zdrowie", rola="marketing", intencja="potencjalny_klient", pewnosc=0.7)
        if not dane_kontaktu.strip() or dane_kontaktu == "Brak danych do klasyfikacji.":
            return TagResult(pewnosc=0.1)
        return TagResult(pewnosc=0.3)

    def koszt_estymowany(self, tokeny_input: int, tokeny_output: int) -> float:
        return (tokeny_input * 0.15e-6) + (tokeny_output * 0.60e-6)


class TestPipelineIntegracja:
    """Testy integracyjne pipeline'u z mockiem."""

    @pytest.fixture
    def classifier(self) -> ContactClassifier:
        provider = MockOpenAIProvider()
        return ContactClassifier(provider, profil="cloud-minimized")

    @pytest.fixture
    def przykladowe_kontakty(self) -> list[dict]:
        return [
            {"email": "jan@acme.com", "company": "Acme Corp", "position": "CEO"},
            {"email": "anna@softdev.pl", "company": "SoftDev S.A.", "position": "CTO"},
            {"email": "kasia@bio.com", "company": "BioHealth", "position": "Marketing Manager"},
            {"email": "pusty@test.com", "company": "", "position": ""},
        ]

    def test_klasyfikuje_wszystkie_kontakty(self, classifier, przykladowe_kontakty):
        """Sprawdza że wszystkie kontakty dostają tagi."""
        for kontakt in przykladowe_kontakty:
            wynik = classifier.klasyfikuj(kontakt)
            assert wynik.status == "ok"
            assert wynik.tag_branza != "nieznane"
            assert wynik.tag_rola != "nieznane"
            assert wynik.tag_intencja != "nieznane"

    def test_rozne_kontakty_maja_rozne_tagi(self, classifier, przykladowe_kontakty):
        """Sprawdza że różne branże dają różne tagi."""
        wyniki = [classifier.klasyfikuj(k) for k in przykladowe_kontakty]
        # Acme = saas, SoftDev = it_tech, BioHealth = zdrowie
        assert wyniki[0].tag_branza == "saas"
        assert wyniki[1].tag_branza == "it_tech"
        assert wyniki[2].tag_branza == "zdrowie"

    def test_pusty_kontakt_dostaje_tag_domyslny(self, classifier, przykladowe_kontakty):
        """Sprawdza że kontakt z pustymi danymi dostaje tag domyślny."""
        wynik = classifier.klasyfikuj(przykladowe_kontakty[3])
        assert wynik.tag_pewnosc < 0.5  # niska pewność

    def test_blad_api_nie_przerywa_pipelineu(self):
        """Sprawdza że błąd API nie przerywa całego pipeline'u."""
        provider = MockOpenAIProvider()

        # Zastępujemy klasyfikuj żeby rzucał wyjątkiem
        original = provider.klasyfikuj
        call_count = [0]

        def failing_classify(dane):
            call_count[0] += 1
            if call_count[0] == 1:  # pierwsze wywołanie fail
                raise RuntimeError("API Error simulated")
            return original(dane)

        provider.klasyfikuj = failing_classify  # type: ignore
        classifier = ContactClassifier(provider, profil="cloud-minimized")

        kontakty = [
            {"email": "fail@test.com", "company": "Test"},
            {"email": "jan@acme.com", "company": "Acme Corp", "position": "CEO"},
        ]

        # Pierwszy kontakt = error, drugi = ok
        wynik1 = classifier.klasyfikuj(kontakty[0])
        wynik2 = classifier.klasyfikuj(kontakty[1])

        assert wynik1.status == "error"
        assert wynik1.tag_branza == "nieznane"
        assert wynik2.status == "ok"
        assert wynik2.tag_branza == "saas"

    def test_klasyfikator_uzywa_cache(self):
        """Sprawdza że cache działa — drugie wywołanie nie idzie do API."""
        provider = MockOpenAIProvider()
        from email_tagger.cache import ClassificationCache

        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".db") as tmp:
            cache = ClassificationCache(Path(tmp.name))
            classifier = ContactClassifier(provider, profil="cloud-minimized", cache=cache)

            kontakt = {"email": "jan@acme.com", "company": "Acme Corp", "position": "CEO"}

            # Pierwsze wywołanie — idzie do API
            wynik1 = classifier.klasyfikuj(kontakt)
            assert provider.call_count >= 1

            # Drugie wywołanie — powinno być z cache
            call_count_before = provider.call_count
            wynik2 = classifier.klasyfikuj(kontakt)

            assert provider.call_count == call_count_before, "Drugie wywołanie poszło do API!"
            assert wynik1.tag_branza == wynik2.tag_branza

    def test_redakcja_przed_wyslaniem(self):
        """Sprawdza że redakcja PII działa przed wysłaniem."""
        kontakt = {
            "email": "jan@acme.com",
            "company": "Acme Corp",
            "notes": "Kontakt zna PESEL 12345678901",
        }

        payload, ostrzezenia = zbuduj_payload(kontakt, "cloud-minimized")
        assert "email" not in payload  # email haszowany
        assert "email_hash" in payload  # hash widoczny

        # Sprawdź że PESEL został wykryty
        assert any("pesel" in o for o in ostrzezenia)
