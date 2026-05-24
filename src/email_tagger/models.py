"""
email_tagger.models — Pydantic modele dla structured outputs.

Kontrakt danych pomiędzy wszystkimi warstwami aplikacji.
Output AI jest walidowany przez te modele zamiast luźnego JSON-a.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator

# =========================================================================
# Taksonomia tagów — enums z pełną dokumentacją
# =========================================================================


class Branza(str, Enum):
    """Branża kontaktu — wybierz JEDNĄ najbardziej pasującą."""

    E_COMMERCE = "e-commerce"
    SAAS = "saas"
    FINTECH = "fintech"
    AGENCJA = "agencja"
    PRODUKCJA = "produkcja"
    EDUKACJA = "edukacja"
    ZDROWIE = "zdrowie"
    NIERUCHOMOSCI = "nieruchomosci"
    CONSULTING = "consulting"
    IT_TECH = "it_tech"
    MEDIA = "media"
    NONPROFIT = "nonprofit"
    HANDEL = "handel"
    INNE = "inne"


class Rola(str, Enum):
    """Rola/zajmowane stanowisko kontaktu."""

    FOUNDER = "founder"
    C_LEVEL = "c_level"
    DYREKTOR = "dyrektor"
    MARKETING = "marketing"
    SPRZEDAZ = "sprzedaz"
    IT = "it"
    HR = "hr"
    OPERACJE = "operacje"
    ADMINISTRACJA = "administracja"
    INNE = "inne_rola"


class Intencja(str, Enum):
    """Intencja kontaktu względem Twojego biznesu."""

    POTENCJALNY_KLIENT = "potencjalny_klient"
    AKTYWNY_PROSPECT = "aktywny_prospect"
    PARTNER = "partner"
    ZIMNY_LEAD = "zimny_lead"
    INWESTOR = "inwestor"
    MEDIA_KONTAKT = "media_kontakt"
    REKRUTER = "rekruter"
    NIE_OKRESLONA = "nieokreslona"


# =========================================================================
# Modele danych
# =========================================================================


class ContactRecord(BaseModel):
    """Pojedynczy kontakt z CSV — dane wejściowe przed przetworzeniem."""

    email: str = Field(..., description="Adres email kontaktu")
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    name: Optional[str] = None
    company: Optional[str] = None
    position: Optional[str] = None
    title: Optional[str] = None
    industry: Optional[str] = None
    notes: Optional[str] = None
    message: Optional[str] = None
    website: Optional[str] = None
    linkedin: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    phone: Optional[str] = None

    @field_validator("email")
    @classmethod
    def _waliduj_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError(f"Nieprawidłowy format email: {v}")
        return v


class TagResult(BaseModel):
    """Wynik klasyfikacji jednego kontaktu przez AI — structured output."""

    branza: Branza = Field(default=Branza.INNE, description="Branża kontaktu")
    rola: Rola = Field(default=Rola.INNE, description="Rola kontaktu")
    intencja: Intencja = Field(default=Intencja.NIE_OKRESLONA, description="Intencja kontaktu")
    pewnosc: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Poziom pewności klasyfikacji (0.0-1.0)",
    )


class ClassifiedContact(BaseModel):
    """Kontakt z przypisanymi tagami — wynik końcowy."""

    # Oryginalne dane (bez PII jeśli redakcja włączona)
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    name: Optional[str] = None
    company: Optional[str] = None
    position: Optional[str] = None
    title: Optional[str] = None
    industry: Optional[str] = None
    notes: Optional[str] = None
    message: Optional[str] = None
    website: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None

    # Tagi
    tag_branza: str = "nieznane"
    tag_rola: str = "nieznane"
    tag_intencja: str = "nieznane"
    tag_pewnosc: float = 0.0

    # Metadane
    blad: Optional[str] = None
    status: str = "ok"  # ok | error | skipped


class BatchResult(BaseModel):
    """Wynik przetworzenia batcha kontaktów."""

    kontakty: list[ClassifiedContact]
    batch_size: int
    sukcesy: int
    bledy: int
    czas_ms: float


class RunReport(BaseModel):
    """Raport z całego przebiegu."""

    total_records: int
    processed: int
    errors: int
    skipped: int
    total_cost_usd: float
    estimated_tokens: int
    duration_seconds: float
    model: str
    privacy_profile: str
    tag_distribution: dict[str, dict[str, int]]
