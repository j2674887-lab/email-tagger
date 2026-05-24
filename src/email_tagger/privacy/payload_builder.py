"""
email_tagger.privacy.payload_builder — Budowa bezpiecznego payloadu dla API.

Łączy dane z kontaktów z polityką prywatności i tworzy
zminimalizowany zestaw danych do wysłania do providera AI.
"""

from __future__ import annotations

from typing import Any, Optional

from email_tagger.privacy import PrivacyPolicy, pobierz_profil
from email_tagger.privacy.redactor import redaguj_kontakt, sprawdz_bezpieczenstwo
from email_tagger.types import PrivacyProfile


_MAPA_POL_NA_ETYKIETY = {
    "email": "Email",
    "email_hash": "Email (hash)",
    "first_name": "Imię",
    "last_name": "Nazwisko",
    "name": "Imię i nazwisko",
    "company": "Firma",
    "position": "Stanowisko",
    "title": "Stanowisko",
    "industry": "Branża (deklarowana)",
    "notes": "Notatki",
    "message": "Treść wiadomości",
    "website": "Strona WWW",
    "linkedin": "LinkedIn",
    "city": "Miasto",
    "country": "Kraj",
}


def zbuduj_payload(
    kontakt: dict[str, Any],
    profil: PrivacyProfile,
) -> tuple[dict[str, Any], list[str]]:
    """
    Buduje bezpieczny payload z danych kontaktu.

    Zwraca (payload, ostrzezenia) gdzie payload to słownik
    z tylko dozwolonymi i zredagowanymi polami,
    a ostrzezenia to lista alertów bezpieczeństwa.
    """
    polityka = pobierz_profil(profil)
    payload = redaguj_kontakt(kontakt, polityka)
    ostrzezenia = sprawdz_bezpieczenstwo(kontakt)
    return payload, ostrzezenia


def sformatuj_payload_dla_prompta(payload: dict[str, Any]) -> str:
    """
    Konwertuje payload na czytelny tekst dla prompta AI.
    Używa polskich etykiet zamiast nazw kolumn.
    """
    linie = []
    for pole, wartosc in payload.items():
        if wartosc is None or (isinstance(wartosc, str) and not wartosc.strip()):
            continue
        etykieta = _MAPA_POL_NA_ETYKIETY.get(pole, pole)
        linie.append(f"{etykieta}: {str(wartosc)[:300]}")  # podwójne zabezpieczenie

    if not linie:
        return "Brak danych do klasyfikacji."

    return "\n".join(linie)
