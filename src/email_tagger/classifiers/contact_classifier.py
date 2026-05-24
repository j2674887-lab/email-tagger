"""
email_tagger.classifiers.contact_classifier — Główna logika klasyfikacji.

Łączy: dane wejściowe -> redakcja PII -> provider AI -> walidacja -> wynik.
To jedyna klasa która "wie" o całym przepływie.

Każdy kontakt jest przetwarzany TYLKO z dozwolonymi polami,
zgodnie z profilem prywatności.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Optional

from email_tagger.cache import ClassificationCache
from email_tagger.models import ClassifiedContact, TagResult
from email_tagger.privacy.payload_builder import (
    sformatuj_payload_dla_prompta,
    zbuduj_payload,
)
from email_tagger.providers.base import BaseProvider
from email_tagger.types import PrivacyProfile

logger = logging.getLogger(__name__)


class ContactClassifier:
    """
    Klasyfikator kontaktów.

    Dla każdego kontaktu:
    1. Buduje bezpieczny payload (redakcja PII, polityka prywatności)
    2. Sprawdza cache
    3. Wysyła do providera AI
    4. Waliduje wynik
    5. Zwraca ClassifiedContact
    """

    def __init__(
        self,
        provider: BaseProvider,
        profil: PrivacyProfile = "cloud-minimized",
        cache: Optional[ClassificationCache] = None,
    ) -> None:
        self.provider = provider
        self.profil = profil
        self.cache = cache

    def klasyfikuj(self, kontakt: dict[str, Any]) -> ClassifiedContact:
        """
        Klasyfikuje pojedynczy kontakt.

        Args:
            kontakt: Słownik z danymi kontaktu (z CSV).

        Returns:
            ClassifiedContact z tagami.
        """
        email = kontakt.get("email", "").strip()

        # Krok 1: Zbuduj bezpieczny payload
        payload, ostrzezenia = zbuduj_payload(kontakt, self.profil)

        # Jeśli payload jest pusty — pomiń
        if not payload:
            return ClassifiedContact(
                email=email,
                status="skipped",
                blad="Brak danych do klasyfikacji po redakcji PII",
            )

        # Krok 2: Sprawdź cache
        if self.cache:
            cached = self.cache.pobierz(payload)
            if cached:
                return ClassifiedContact(
                    email=email,
                    first_name=kontakt.get("first_name"),
                    last_name=kontakt.get("last_name"),
                    name=kontakt.get("name"),
                    company=kontakt.get("company"),
                    position=kontakt.get("position"),
                    industry=kontakt.get("industry"),
                    tag_branza=cached.get("branza", "nieznane"),
                    tag_rola=cached.get("rola", "nieznane"),
                    tag_intencja=cached.get("intencja", "nieokreslona"),
                    tag_pewnosc=cached.get("pewnosc", 0.0),
                    status="ok",
                    blad=None,
                )

        # Krok 3: Sformatuj dla prompta
        dane_dla_ai = sformatuj_payload_dla_prompta(payload)

        # Krok 4: Wywołaj provider
        start = time.time()
        try:
            wynik: TagResult = self.provider.klasyfikuj(dane_dla_ai)
            czas_api = (time.time() - start) * 1000
        except Exception as e:
            czas_api = (time.time() - start) * 1000
            logger.error("Błąd klasyfikacji %s: %s", email, str(e)[:100])
            return ClassifiedContact(
                email=email,
                tag_branza="nieznane",
                tag_rola="nieznane",
                tag_intencja="nieznane",
                tag_pewnosc=0.0,
                status="error",
                blad=str(e)[:200],
            )

        # Krok 5: Zapisz w cache
        wynik_dict = {
            "branza": wynik.branza.value,
            "rola": wynik.rola.value,
            "intencja": wynik.intencja.value,
            "pewnosc": wynik.pewnosc,
        }
        if self.cache:
            self.cache.zapisz(payload, wynik_dict)

        # Krok 6: Zwróć rezultat
        return ClassifiedContact(
            email=email,
            first_name=kontakt.get("first_name"),
            last_name=kontakt.get("last_name"),
            name=kontakt.get("name"),
            company=kontakt.get("company"),
            position=kontakt.get("position") or kontakt.get("title"),
            industry=kontakt.get("industry"),
            notes=kontakt.get("notes"),
            website=kontakt.get("website"),
            city=kontakt.get("city"),
            country=kontakt.get("country"),
            tag_branza=wynik.branza.value,
            tag_rola=wynik.rola.value,
            tag_intencja=wynik.intencja.value,
            tag_pewnosc=wynik.pewnosc,
            status="ok",
            blad=None,
        )
