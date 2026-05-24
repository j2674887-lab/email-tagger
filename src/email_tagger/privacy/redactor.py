"""
email_tagger.privacy.redactor — Maskowanie i czyszczenie PII.

Zanim jakiekolwiek dane trafią do providera AI,
przechodzą przez redaktor który stosuje politykę prywatności.
"""

from __future__ import annotations

import hashlib
from typing import Any, Optional

from email_tagger.models import ContactRecord
from email_tagger.privacy import PrivacyPolicy, maskuj_pii
from email_tagger.privacy import wykryj_pii as wykryj_pii_w_tekscie


def haszuj_email(email: str) -> str:
    """Zwraca SHA-256 hash emaila zamiast surowego adresu."""
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()[:16]


def redaguj_kontakt(
    kontakt: dict[str, Any],
    polityka: PrivacyPolicy,
) -> dict[str, Any]:
    """
    Stosuje politykę prywatności do słownika z danymi kontaktu.

    1. Przycina wszystkie pola do maks_dlugosc_pola
    2. Maskuje PII w notatkach/message jeśli polityka wymaga
    3. Hashuje email jeśli polityka wymaga
    4. Zwraca TYLKO dozwolone pola
    """
    wynik: dict[str, Any] = {}

    for pole, wartosc in kontakt.items():
        if wartosc is None:
            continue
        if not isinstance(wartosc, str):
            wartosc = str(wartosc)
        if not wartosc.strip():
            continue

        # Przycinanie długości — zabezpieczenie przed ogromnymi polami
        wartosc = wartosc.strip()[: polityka.maks_dlugosc_pola]

        wynik[pole] = wartosc

    # Hashowanie emaila
    email_raw = wynik.get("email", "")
    if email_raw and polityka.maskuj_email:
        wynik["email_hash"] = haszuj_email(email_raw)
        del wynik["email"]

    # Maskowanie PII w polach tekstowych
    if polityka.maskuj_pii_w_notatkach:
        for pole_teskstowe in ["notes", "message"]:
            if pole_teskstowe in wynik:
                wynik[pole_teskstowe] = maskuj_pii(wynik[pole_teskstowe])

    # Filtrowanie — tylko dozwolone pola
    wynik_final = {}
    for pole in polityka.dozwolone_pola:
        if pole in wynik:
            wynik_final[pole] = wynik[pole]

    return wynik_final


def sprawdz_bezpieczenstwo(
    kontakt: dict[str, Any],
) -> list[str]:
    """
    Sprawdza czy kontakt zawiera potencjalnie wrażliwe dane
    które nie powinny trafić do API. Zwraca listę ostrzeżeń.
    """
    ostrzezenia: list[str] = []

    for pole, wartosc in kontakt.items():
        if not isinstance(wartosc, str):
            continue

        znalezione = wykryj_pii_w_tekscie(wartosc)
        for pii in znalezione:
            if pii["typ"] in ("pesel", "konto_bank", "karta_kredyt"):
                ostrzezenia.append(
                    f"Pole '{pole}' zawiera {pii['typ']}: {pii['wartosc'][:20]}..."
                )

    return ostrzezenia
