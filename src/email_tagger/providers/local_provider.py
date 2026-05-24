"""
email_tagger.providers.local_provider — Lokalny provider AI (llama.cpp).

Dla klientów którzy wymagają 100% lokalnego przetwarzania
— żadne dane nie opuszczają maszyny.
Wymaga: pip install email-tagger[local]
"""

from __future__ import annotations

import json
import logging
import re
from typing import Optional

from email_tagger.models import Branza, Intencja, Rola, TagResult
from email_tagger.providers.base import BaseProvider
from email_tagger.types import ProviderConfig

logger = logging.getLogger(__name__)

PROMPT_SYSTEM = """Jesteś asystentem do klasyfikacji kontaktów biznesowych.

Odpowiedz TYLKO JSON-em w formacie:
{"branza": "...", "rola": "...", "intencja": "...", "pewnosc": 0.0}

branza: e-commerce | saas | fintech | agencja | produkcja | edukacja | zdrowie | nieruchomosci | consulting | it_tech | media | nonprofit | handel | inne
rola: founder | c_level | dyrektor | marketing | sprzedaz | it | hr | operacje | administracja | inne_rola
intencja: potencjalny_klient | aktywny_prospect | partner | zimny_lead | inwestor | media_kontakt | rekruter | nieokreslona
pewnosc: liczba 0.0-1.0"""


class LocalProvider(BaseProvider):
    """Provider używający lokalnego modelu przez llama.cpp."""

    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        self._model: object = None  # lazy init

    @property
    def nazwa(self) -> str:
        return f"local:{self.config.model}"

    def _init_model(self) -> None:
        """Ładuje lokalny model GGUF."""
        if self._model is not None:
            return
        try:
            from llama_cpp import Llama  # type: ignore[import-untyped]
        except ImportError:
            raise ImportError(
                "Brak biblioteki 'llama-cpp-python'. "
                "Zainstaluj: pip install email-tagger[local]"
            )

        sciezka = self.config.model
        self._model = Llama(
            model_path=sciezka,
            n_ctx=2048,
            n_threads=4,
            verbose=False,
        )

    def klasyfikuj(self, dane_kontaktu: str) -> TagResult:
        """Klasyfikuje kontakt używając lokalnego modelu."""
        self._init_model()

        try:
            prompt = f"{PROMPT_SYSTEM}\n\nDane kontaktu:\n{dane_kontaktu}\n\nJSON:"
            output = self._model(
                prompt,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
                stop=["}", "\n\n"],
            )
            tekst = output["choices"][0]["text"].strip() + "}"

            match_json = re.search(r'\{.*\}', tekst, re.DOTALL)
            if not match_json:
                return TagResult()

            data = json.loads(match_json.group())
            return TagResult(
                branza=self._safe_enum(Branza, data.get("branza"), Branza.INNE),
                rola=self._safe_enum(Rola, data.get("rola"), Rola.INNE),
                intencja=self._safe_enum(Intencja, data.get("intencja"), Intencja.NIE_OKRESLONA),
                pewnosc=min(max(float(data.get("pewnosc", 0.5)), 0.0), 1.0),
            )

        except Exception as e:
            logger.error("Błąd lokalnego modelu: %s", str(e))
            return TagResult()

    def koszt_estymowany(self, tokeny_input: int, tokeny_output: int) -> float:
        """Lokalny model = brak kosztów API."""
        return 0.0

    @staticmethod
    def _safe_enum(enum_klasa, wartosc: object, domyslna) -> object:
        if not isinstance(wartosc, str):
            return domyslna
        try:
            return enum_klasa(wartosc.strip().lower())
        except (ValueError, AttributeError):
            return domyslna
