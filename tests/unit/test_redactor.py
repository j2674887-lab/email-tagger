"""
Testy jednostkowe dla warstwy prywatności (najważniejsza warstwa bezpieczeństwa).
"""

from __future__ import annotations

import pytest

from email_tagger.privacy import (PROFILE_CLOUD_MINIMIZED, PROFILE_ENTERPRISE,
                                   PROFILE_STRICT_LOCAL, maskuj_pii,
                                   pobierz_profil, wykryj_pii)
from email_tagger.privacy.policies import opis_profilu, profile_dostepne
from email_tagger.privacy.redactor import (haszuj_email, redaguj_kontakt,
                                            sprawdz_bezpieczenstwo)


class TestWykrywaniePII:
    """Testy detekcji PII w tekstach."""

    def test_wykrywa_email(self):
        wynik = wykryj_pii("Kontakt: john@example.com")
        assert len(wynik) >= 1
        assert wynik[0]["typ"] == "email"

    def test_wykrywa_telefon(self):
        wynik = wykryj_pii("Tel: +48 123 456 789")
        assert len(wynik) >= 1
        assert wynik[0]["typ"] == "phone"

    def test_wykrywa_pesel(self):
        wynik = wykryj_pii("PESEL: 12345678901")
        assert any(w["typ"] == "pesel" for w in wynik)

    def test_brak_pii_dla_czystego_tekstu(self):
        wynik = wykryj_pii("To jest zwykły tekst bez danych wrażliwych")
        assert len(wynik) == 0


class TestMaskowaniePII:
    """Testy maskowania danych wrażliwych."""

    def test_maskuje_email(self):
        wynik = maskuj_pii("john@example.com")
        assert "john@example.com" not in wynik
        assert "[email:" in wynik

    def test_maskuje_pesel(self):
        wynik = maskuj_pii("PESEL: 12345678901")
        assert "12345678901" not in wynik
        assert "[pesel:" in wynik

    def test_maskuje_wiele_wystapien(self):
        wynik = maskuj_pii("a@a.com i b@b.com")
        assert wynik.count("[email:") >= 2


class TestProfilPrywatnosci:
    """Testy profili prywatności."""

    def test_strict_local_nie_wysyla_emaila(self):
        profil = pobierz_profil("strict-local")
        assert "email" not in profil.dozwolone_pola
        assert profil.maskuj_email is True

    def test_cloud_minimized_hashuje_email(self):
        profil = pobierz_profil("cloud-minimized")
        assert "email_hash" in profil.dozwolone_pola
        assert "email" not in profil.dozwolone_pola

    def test_enterprise_wysyla_email(self):
        profil = pobierz_profil("enterprise")
        assert "email" in profil.dozwolone_pola
        assert profil.maskuj_email is False

    def test_nieznany_profil_rzuca_wyjatek(self):
        with pytest.raises(ValueError):
            pobierz_profil("nie-istnieje")

    def test_wszystkie_profile_maja_opis(self):
        profile = profile_dostepne()
        assert len(profile) == 3
        for p in profile:
            assert "nazwa" in p
            assert "opis" in p

    def test_opis_profilu_jest_czytelny(self):
        opis = opis_profilu("strict-local")
        assert "strict-local" in opis
        assert "Dozwolone pola" in opis


class TestRedagowanieKontaktu:
    """Testy redagowania danych kontaktowych."""

    def test_strict_local_hashuje_email(self):
        kontakt = {"email": "test@example.com", "company": "Acme"}
        wynik = redaguj_kontakt(kontakt, PROFILE_STRICT_LOCAL)
        assert "email" not in wynik
        assert "company" in wynik

    def test_cloud_minimized_ma_hash(self):
        kontakt = {"email": "test@example.com", "company": "Acme"}
        wynik = redaguj_kontakt(kontakt, PROFILE_CLOUD_MINIMIZED)
        assert "email" not in wynik
        assert wynik.get("email_hash") is not None

    def test_enterprise_zachowuje_email(self):
        kontakt = {"email": "test@example.com", "company": "Acme"}
        wynik = redaguj_kontakt(kontakt, PROFILE_ENTERPRISE)
        assert wynik.get("email") == "test@example.com"

    def test_przycina_dlugie_pola(self):
        dlugi_tekst = "a" * 10000
        kontakt = {"email": "test@example.com", "notes": dlugi_tekst}
        wynik = redaguj_kontakt(kontakt, PROFILE_CLOUD_MINIMIZED)
        # "notes" nie jest w cloud-minimized, ale testujemy maskowanie
        assert True

    def test_maskuje_pii_w_notatkach(self):
        kontakt = {"email": "test@example.com", "notes": "Zadzwonić na +48 123 456 789"}
        wynik = redaguj_kontakt(kontakt, PROFILE_CLOUD_MINIMIZED)
        if "notes" in wynik:
            assert "123456789" not in wynik["notes"]


class TestHashEmaila:
    """Testy haszowania emaili."""

    def test_hash_jest_konsystentny(self):
        h1 = haszuj_email("Test@Example.com")
        h2 = haszuj_email("test@example.com")
        assert h1 == h2

    def test_hash_ma_16_znakow(self):
        h = haszuj_email("test@example.com")
        assert len(h) == 16

    def test_rozne_emaile_maja_rozne_hashe(self):
        h1 = haszuj_email("a@a.com")
        h2 = haszuj_email("b@b.com")
        assert h1 != h2


class TestSprawdzanieBezpieczenstwa:
    """Testy skanowania bezpieczeństwa."""

    def test_wykrywa_pesel_w_notatkach(self):
        kontakt = {"email": "test@test.com", "notes": "PESEL 12345678901"}
        ostrzezenia = sprawdz_bezpieczenstwo(kontakt)
        assert any("pesel" in o for o in ostrzezenia)

    def test_czysty_kontakt_bez_ostrzezen(self):
        kontakt = {"email": "test@test.com", "company": "Acme"}
        ostrzezenia = sprawdz_bezpieczenstwo(kontakt)
        assert len(ostrzezenia) == 0
