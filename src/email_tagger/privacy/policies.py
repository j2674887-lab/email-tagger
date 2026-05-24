"""
email_tagger.privacy.policies — Funkcje pomocnicze dla polityk prywatności.

Umożliwia tworzenie własnych profili przez użytkownika (config-first).
"""

from __future__ import annotations

from email_tagger.privacy import PrivacyPolicy, pobierz_profil
from email_tagger.types import PrivacyProfile


def opis_profilu(profil: PrivacyProfile) -> str:
    """Zwraca czytelny opis profilu prywatności."""
    p = pobierz_profil(profil)
    return (
        f"[{p.nazwa}] {p.opis}\n"
        f"  Dozwolone pola: {', '.join(p.dozwolone_pola)}\n"
        f"  Maskowanie emaila: {'TAK' if p.maskuj_email else 'NIE'}\n"
        f"  Maskowanie PII: {'TAK' if p.maskuj_pii_w_notatkach else 'NIE'}\n"
        f"  Maks. długość pola: {p.maks_dlugosc_pola} znaków\n"
        f"  Wymagaj zgody: {'TAK' if p.wymagaj_zgody else 'NIE'}"
    )


def profile_dostepne() -> list[dict]:
    """Zwraca listę dostępnych profili z opisami."""
    from email_tagger.privacy import (
        PROFILE_CLOUD_MINIMIZED,
        PROFILE_ENTERPRISE,
        PROFILE_STRICT_LOCAL,
    )
    return [
        {
            "nazwa": p.nazwa,
            "opis": p.opis,
            "pola": p.dozwolone_pola,
            "maskuje_email": p.maskuj_email,
        }
        for p in [PROFILE_STRICT_LOCAL, PROFILE_CLOUD_MINIMIZED, PROFILE_ENTERPRISE]
    ]
