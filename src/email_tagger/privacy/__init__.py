"""
email_tagger.privacy — Warstwa bezpieczeństwa danych.

Kontroluje które pola mogą opuścić maszynę, maskuje PII,
i wymusza politykę prywatności per profil.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from email_tagger.types import PrivacyProfile

# =========================================================================
# Detekcja PII — regexy dla najczęstszych wzorców
# =========================================================================

# Wzorce PII — rozszerzalna lista
_PATTERNY_PII: list[tuple[str, str, str]] = [
    ("email", r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", "***@***"),
    ("pesel", r"\b\d{11}\b", "***********"),
    ("phone", r"\+?\d[\d\s\-\(\)]{6,}\d", "***"),
    ("nip", r"\d{10}", "**********"),
    ("regon", r"\d{9}", "*********"),
    ("konto_bank", r"PL\d{26}", "PL**************************"),
    ("karta_kredyt", r"\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}", "****-****-****-****"),
]


def wykryj_pii(tekst: str) -> list[dict]:
    """
    Przeszukuje tekst pod kątem znanych wzorców PII.
    Zwraca listę wykrytych elementów z typem i pozycją.
    """
    wyniki = []
    for typ, wzorzec, _mask in _PATTERNY_PII:
        for match in re.finditer(wzorzec, tekst):
            wyniki.append(
                {
                    "typ": typ,
                    "wartosc": match.group(),
                    "start": match.start(),
                    "koniec": match.end(),
                }
            )
    return wyniki


def maskuj_pii(tekst: str) -> str:
    """Maskuje wszystkie wykryte PII w tekście."""
    for typ, wzorzec, maska in _PATTERNY_PII:
        tekst = re.sub(wzorzec, f"[{typ}:{maska}]", tekst)
    return tekst


# =========================================================================
# Polityki prywatności
# =========================================================================


@dataclass
class PrivacyPolicy:
    """
    Definiuje co wolno wysłać do API w danym profilu.

    - `dozwolone_pola`: lista pól które mogą trafić do providera
    - `maskuj_email`: czy email ma być hashowany przed wysłaniem
    - `maskuj_pii_w_notatkach`: czy wycinać PII z pól tekstowych
    - `maks_dlugosc_pola`: max znaków na pole (zabezpieczenie przed leakiem)
    - `wymagaj_zgody`: czy wymagać potwierdzenia użytkownika przed runem
    """

    nazwa: str
    opis: str
    dozwolone_pola: list[str] = field(default_factory=list)
    maskuj_email: bool = True
    maskuj_pii_w_notatkach: bool = True
    maks_dlugosc_pola: int = 300
    wymagaj_zgody: bool = True


# Predefiniowane profile
PROFILE_STRICT_LOCAL = PrivacyPolicy(
    nazwa="strict-local",
    opis="Żadne dane nie opuszczają maszyny. Używa lokalnego modelu (llama.cpp).",
    dozwolone_pola=["company", "position", "title", "industry"],
    maskuj_email=True,
    maskuj_pii_w_notatkach=True,
    maks_dlugosc_pola=200,
    wymagaj_zgody=False,  # lokalnie = bezpiecznie
)

PROFILE_CLOUD_MINIMIZED = PrivacyPolicy(
    nazwa="cloud-minimized",
    opis="Minimalny zestaw pól wysyłany do OpenAI. Email hashowany.",
    dozwolone_pola=["email_hash", "company", "position", "title", "industry"],
    maskuj_email=True,
    maskuj_pii_w_notatkach=True,
    maks_dlugosc_pola=300,
    wymagaj_zgody=True,
)

PROFILE_ENTERPRISE = PrivacyPolicy(
    nazwa="enterprise",
    opis="Pełne dane, ale z gwarancją zero-data-retention u providera.",
    dozwolone_pola=[
        "email",
        "first_name",
        "last_name",
        "name",
        "company",
        "position",
        "title",
        "industry",
        "notes",
        "message",
        "website",
        "city",
        "country",
    ],
    maskuj_email=False,
    maskuj_pii_w_notatkach=True,
    maks_dlugosc_pola=1000,
    wymagaj_zgody=True,
)


def pobierz_profil(profil: PrivacyProfile) -> PrivacyPolicy:
    """Zwraca politykę prywatności dla nazwanego profilu."""
    mapa = {
        "strict-local": PROFILE_STRICT_LOCAL,
        "cloud-minimized": PROFILE_CLOUD_MINIMIZED,
        "enterprise": PROFILE_ENTERPRISE,
    }
    if profil not in mapa:
        raise ValueError(f"Nieznany profil prywatności: {profil}. Dostępne: {', '.join(mapa.keys())}")
    return mapa[profil]
