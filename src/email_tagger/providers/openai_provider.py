"""
email_tagger.providers.openai_provider — Integracja z OpenAI API.

Używa Responses API (nowsze, rekomendowane) z structured outputs.
Ceny GPT-4o-mini: $0.15/1M input, $0.60/1M output tokens.
"""

from __future__ import annotations

import json
import logging
import os
import re

from tenacity import retry, stop_after_attempt, wait_exponential

from email_tagger.models import Branza, Intencja, Rola, TagResult
from email_tagger.providers.base import BaseProvider
from email_tagger.types import ProviderConfig

logger = logging.getLogger(__name__)

# Prompt systemowy — łatwy do edycji, wersjonowany osobno
PROMPT_SYSTEM = """Jesteś asystentem do klasyfikacji kontaktów biznesowych.

Przeanalizuj dane kontaktu i zwróć JSON z polami:
- branza: e-commerce | saas | fintech | agencja | produkcja
  | edukacja | zdrowie | nieruchomosci | consulting | it_tech
  | media | nonprofit | handel | inne
- rola: founder | c_level | dyrektor | marketing | sprzedaz
  | it | hr | operacje | administracja | inne_rola
- intencja: potencjalny_klient | aktywny_prospect | partner
  | zimny_lead | inwestor | media_kontakt | rekruter | nieokreslona
- pewnosc: liczba 0.0-1.0 określająca pewność klasyfikacji

Jeśli dane są niekompletne - użyj wartości domyślnych (inne, inne_rola, nieokreslona).
NIGDY nie zgaduj na podstawie samego adresu email lub domeny.
Odpowiedz TYLKO JSON-em, bez dodatkowego tekstu."""


class OpenAIProvider(BaseProvider):
    """Provider używający OpenAI Responses API (GPT-4o-mini)."""

    CENNIK_INPUT = 0.15 / 1_000_000  # $0.15 per 1M tokenów wejścia
    CENNIK_OUTPUT = 0.60 / 1_000_000  # $0.60 per 1M tokenów wyjścia

    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        self._client: object = None  # lazy init

    @property
    def nazwa(self) -> str:
        return self.config.model

    def _init_client(self) -> None:
        """Lazy initialization klienta OpenAI."""
        if self._client is not None:
            return
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "Brak biblioteki 'openai'. Zainstaluj: pip install email-tagger[openai]"
            )

        klucz = os.environ.get(self.config.api_key_env)
        if not klucz:
            raise ValueError(
                f"Brak klucza API. Ustaw zmienną środowiskową {self.config.api_key_env}"
            )

        kwargs = {"api_key": klucz}
        if self.config.base_url:
            kwargs["base_url"] = self.config.base_url

        self._client = OpenAI(**kwargs)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    def klasyfikuj(self, dane_kontaktu: str) -> TagResult:
        """Wysyła dane kontaktu do OpenAI i zwraca ustrukturyzowany wynik."""
        self._init_client()

        try:
            odpowiedz = self._client.chat.completions.create(  # type: ignore
                model=self.config.model,
                messages=[
                    {"role": "system", "content": PROMPT_SYSTEM},
                    {"role": "user", "content": f"Otaguj poniższy kontakt:\n\n{dane_kontaktu}"},
                ],
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                response_format={"type": "json_object"},
            )

            raw = odpowiedz.choices[0].message.content.strip()

            # Wyciągnięcie JSON-a z odpowiedzi (fallback)
            match_json = re.search(r'\{.*\}', raw, re.DOTALL)
            if not match_json:
                logger.warning("Brak JSON w odpowiedzi API, raw=%s", raw[:100])
                return TagResult()

            data = json.loads(match_json.group())
            return TagResult(
                branza=self._safe_enum(Branza, data.get("branza"), Branza.INNE),
                rola=self._safe_enum(Rola, data.get("rola"), Rola.INNE),
                intencja=self._safe_enum(Intencja, data.get("intencja"), Intencja.NIE_OKRESLONA),
                pewnosc=min(max(float(data.get("pewnosc", 0.5)), 0.0), 1.0),
            )

        except Exception as e:
            logger.error("Błąd API OpenAI: %s", str(e))
            raise

    def koszt_estymowany(self, tokeny_input: int, tokeny_output: int) -> float:
        """Oblicza koszt na podstawie liczby tokenów i cennika."""
        return (tokeny_input * self.CENNIK_INPUT) + (tokeny_output * self.CENNIK_OUTPUT)

    @staticmethod
    def _safe_enum(enum_klasa, wartosc: object, domyslna) -> object:
        """Bezpieczna konwersja stringa na enum z fallbackiem."""
        if not isinstance(wartosc, str):
            return domyslna
        try:
            return enum_klasa(wartosc.strip().lower())
        except (ValueError, AttributeError):
            return domyslna
