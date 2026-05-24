"""
Testy jednostkowe dla modeli Pydantic i walidacji structured outputs.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from email_tagger.models import (Branza, ClassifiedContact, ContactRecord,
                                   Intencja, Rola, RunReport, TagResult)


class TestContactRecord:
    """Testy walidacji ContactRecord."""

    def test_poprawny_email(self):
        kontakt = ContactRecord(email="test@example.com")
        assert kontakt.email == "test@example.com"

    def test_email_z_duzych_liter(self):
        kontakt = ContactRecord(email="TEST@Example.COM")
        assert kontakt.email == "test@example.com"  # lowercase

    def test_niepoprawny_email(self):
        with pytest.raises(ValidationError):
            ContactRecord(email="nie-email")

    def test_pusty_email(self):
        with pytest.raises(ValidationError):
            ContactRecord(email="")

    def test_opcjonalne_pola(self):
        kontakt = ContactRecord(
            email="test@test.com",
            first_name="Jan",
            company="Acme",
            position="CEO",
        )
        assert kontakt.first_name == "Jan"
        assert kontakt.company == "Acme"

    def test_wszystkie_pola_opcjonalne_oprocz_email(self):
        kontakt = ContactRecord(email="a@b.com")
        assert kontakt.first_name is None
        assert kontakt.last_name is None


class TestEnums:
    """Testy enumów taksonomii."""

    def test_branza_ma_14_wartosci(self):
        assert len(Branza) == 14

    def test_rola_ma_10_wartosci(self):
        assert len(Rola) == 10

    def test_intencja_ma_8_wartosci(self):
        assert len(Intencja) == 8

    def test_branza_domyslna_to_inne(self):
        assert Branza.INNE.value == "inne"

    def test_rola_domyslna_to_inne_rola(self):
        assert Rola.INNE.value == "inne_rola"

    def test_intencja_domyslna_to_nieokreslona(self):
        assert Intencja.NIE_OKRESLONA.value == "nieokreslona"


class TestTagResult:
    """Testy wyniku klasyfikacji."""

    def test_domyslne_wartosci(self):
        wynik = TagResult()
        assert wynik.branza == Branza.INNE
        assert wynik.rola == Rola.INNE
        assert wynik.intencja == Intencja.NIE_OKRESLONA
        assert wynik.pewnosc == 0.5

    def test_pewnosc_w_zakresie(self):
        with pytest.raises(ValidationError):
            TagResult(pewnosc=2.0)

    def test_poprawny_wynik(self):
        wynik = TagResult(
            branza="saas",
            rola="founder",
            intencja="potencjalny_klient",
            pewnosc=0.85,
        )
        assert wynik.branza == Branza.SAAS
        assert wynik.pewnosc == 0.85

    def test_pewnosc_0_tez_ok(self):
        wynik = TagResult(pewnosc=0.0)
        assert wynik.pewnosc == 0.0


class TestClassifiedContact:
    """Testy finalnego kontaktu z tagami."""

    def test_domyslne_wartosci(self):
        kontakt = ClassifiedContact(email="test@test.com")
        assert kontakt.tag_branza == "nieznane"
        assert kontakt.status == "ok"

    def test_z_tagami(self):
        kontakt = ClassifiedContact(
            email="test@test.com",
            company="Acme",
            tag_branza="saas",
            tag_rola="founder",
            tag_intencja="partner",
            tag_pewnosc=0.9,
        )
        assert kontakt.tag_branza == "saas"
        assert kontakt.company == "Acme"

    def test_z_bledem(self):
        kontakt = ClassifiedContact(
            email="test@test.com",
            status="error",
            blad="API Error",
        )
        assert kontakt.status == "error"
        assert kontakt.blad == "API Error"


class TestRunReport:
    """Testy raportu runa."""

    def test_wymagane_pola(self):
        raport = RunReport(
            total_records=100,
            processed=95,
            errors=5,
            skipped=0,
            total_cost_usd=0.05,
            estimated_tokens=15000,
            duration_seconds=30.5,
            model="gpt-4o-mini",
            privacy_profile="cloud-minimized",
            tag_distribution={"branze": {"saas": 50}, "role": {"founder": 30}, "intencje": {}},
        )
        assert raport.total_records == 100
        assert raport.model == "gpt-4o-mini"
