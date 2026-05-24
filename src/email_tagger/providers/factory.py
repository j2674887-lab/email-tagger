"""
email_tagger.providers.factory — Fabryka providerów.

Wybiera odpowiedniego providera na podstawie konfiguracji i profilu prywatności.
"""

from __future__ import annotations

from email_tagger.providers.base import BaseProvider
from email_tagger.providers.local_provider import LocalProvider
from email_tagger.providers.openai_provider import OpenAIProvider
from email_tagger.types import PrivacyProfile, ProviderConfig


_KONFIGI_DOMYSLNE: dict[str, ProviderConfig] = {
    "openai": ProviderConfig(
        name="openai",
        model="gpt-4o-mini",
        api_key_env="OPENAI_API_KEY",
        supports_structured_output=True,
    ),
    "openai-gpt35": ProviderConfig(
        name="openai",
        model="gpt-3.5-turbo",
        api_key_env="OPENAI_API_KEY",
        supports_structured_output=False,
    ),
    "local": ProviderConfig(
        name="local",
        model="models/llama-3.2-3b-instruct-q4.gguf",
        api_key_env="",
        supports_structured_output=False,
    ),
}


def stworz_provider(
    nazwa: str = "openai",
    model: str = "gpt-4o-mini",
    profil: PrivacyProfile = "cloud-minimized",
    **kwargs,
) -> BaseProvider:
    """
    Fabryka providerów.

    Args:
        nazwa: Nazwa providera ('openai', 'local').
        model: Nazwa modelu lub ścieżka do pliku GGUF.
        profil: Profil prywatności (wpływa na wybór providera).
        **kwargs: Dodatkowe parametry dla ProviderConfig.

    Returns:
        Zainicjalizowany provider.
    """
    # Dla strict-local wymuszamy lokalny provider
    if profil == "strict-local":
        nazwa = "local"
        if model == "gpt-4o-mini":
            model = "models/llama-3.2-3b-instruct-q4.gguf"

    if nazwa == "local":
        config = ProviderConfig(
            name="local",
            model=model,
            api_key_env="",
            supports_structured_output=False,
            **kwargs,
        )
        return LocalProvider(config)

    if nazwa == "openai":
        config = ProviderConfig(
            name="openai",
            model=model,
            api_key_env="OPENAI_API_KEY",
            supports_structured_output=True,
            **kwargs,
        )
        return OpenAIProvider(config)

    raise ValueError(
        f"Nieznany provider: {nazwa}. Dostępne: openai, local"
    )
