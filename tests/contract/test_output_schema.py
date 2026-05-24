"""
Testy kontraktu: output schema.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from email_tagger.models import Branza, ClassifiedContact, Intencja, Rola, TagResult


class TestOutputSchema:
    """Sprawdza że output modelu zawsze pasuje do schematu."""

    @pytest.fixture
    def schema_json(self) -> dict:
        sciezka = Path(__file__).parent.parent.parent / "prompts" / "contact_tagging.v1.schema.json"
        with open(sciezka) as f:
            return json.load(f)

    def test_schema_ma_wymagane_pola(self, schema_json: dict):
        assert "branza" in schema_json["properties"]
        assert "rola" in schema_json["properties"]
        assert "intencja" in schema_json["properties"]
        assert "pewnosc" in schema_json["properties"]

    def test_schema_wymaga_4_pol(self, schema_json: dict):
        assert len(schema_json["required"]) == 4

    def test_branza_enum_zgodny_z_modelem(self, schema_json: dict):
        enum_z_schemy = set(schema_json["properties"]["branza"]["enum"])
        enum_z_modelu = {b.value for b in Branza}
        assert enum_z_schemy == enum_z_modelu, (
            f"Różnica: schema={enum_z_schemy - enum_z_modelu}, "
            f"model={enum_z_modelu - enum_z_schemy}"
        )

    def test_rola_enum_zgodny_z_modelem(self, schema_json: dict):
        enum_z_schemy = set(schema_json["properties"]["rola"]["enum"])
        enum_z_modelu = {r.value for r in Rola}
        assert enum_z_schemy == enum_z_modelu

    def test_intencja_enum_zgodna_z_modelem(self, schema_json: dict):
        enum_z_schemy = set(schema_json["properties"]["intencja"]["enum"])
        enum_z_modelu = {i.value for i in Intencja}
        assert enum_z_schemy == enum_z_modelu

    def test_tag_result_zawsze_ma_wartosci_domyslne(self):
        """Nawet pusty TagResult musi być spójny ze schemą."""
        wynik = TagResult()
        branze = {b.value for b in Branza}
        role = {r.value for r in Rola}
        intencje = {i.value for i in Intencja}

        assert wynik.branza.value in branze
        assert wynik.rola.value in role
        assert wynik.intencja.value in intencje
        assert 0.0 <= wynik.pewnosc <= 1.0

    def test_classified_contact_zawsze_ma_wartosci(self):
        """Nawet pusty ClassifiedContact musi być spójny."""
        kontakt = ClassifiedContact(email="test@test.com")
        assert isinstance(kontakt.tag_branza, str)
        assert isinstance(kontakt.tag_rola, str)
        assert isinstance(kontakt.tag_intencja, str)
        assert isinstance(kontakt.tag_pewnosc, float)
