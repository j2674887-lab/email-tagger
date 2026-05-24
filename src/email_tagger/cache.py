"""
email_tagger.cache — Lokalny cache wyników klasyfikacji.

Unika wielokrotnego wysyłania tych samych danych do API.
Klucz cache: hash znormalizowanych danych wejściowych.
"""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class ClassificationCache:
    """
    SQLite-based cache dla wyników klasyfikacji.

    Przechowuje hash payloadu -> wynik TagResult jako JSON.
    Domyślnie w ~/.email-tagger/cache.db z TTL 30 dni.
    """

    def __init__(self, sciezka: Optional[Path] = None) -> None:
        if sciezka is None:
            sciezka = Path.home() / ".email-tagger" / "cache.db"
        self.sciezka = sciezka
        self.sciezka.parent.mkdir(parents=True, exist_ok=True)
        self._conn: Optional[sqlite3.Connection] = None

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.sciezka))
            self._conn.execute(
                """CREATE TABLE IF NOT EXISTS cache (
                    klucz TEXT PRIMARY KEY,
                    wynik TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_cache_created ON cache(created_at)"
            )
            self._conn.commit()
        return self._conn

    def klucz(self, payload: dict[str, Any]) -> str:
        """Generuje klucz cache z payloadu."""
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()

    def pobierz(self, payload: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Próbuje pobrać wynik z cache."""
        k = self.klucz(payload)
        row = self.conn.execute(
            "SELECT wynik FROM cache WHERE klucz = ?", (k,)
        ).fetchone()
        if row:
            logger.debug("Cache HIT: %s", k[:12])
            return json.loads(row[0])
        logger.debug("Cache MISS: %s", k[:12])
        return None

    def zapisz(self, payload: dict[str, Any], wynik: dict[str, Any]) -> None:
        """Zapisuje wynik do cache."""
        k = self.klucz(payload)
        self.conn.execute(
            "INSERT OR REPLACE INTO cache (klucz, wynik) VALUES (?, ?)",
            (k, json.dumps(wynik, ensure_ascii=False)),
        )
        self.conn.commit()

    def czysc_stare(self, dni: int = 30) -> int:
        """Usuwa wpisy starsze niż N dni. Zwraca liczbę usuniętych."""
        usuniete = self.conn.execute(
            "DELETE FROM cache WHERE created_at < datetime('now', ?)",
            (f"-{dni} days",),
        ).rowcount
        self.conn.commit()
        if usuniete:
            logger.info("Wyczyszczono %d starych wpisów cache", usuniete)
        return usuniete

    def statystyki(self) -> dict:
        """Zwraca statystyki cache."""
        total = self.conn.execute("SELECT COUNT(*) FROM cache").fetchone()[0]
        return {
            "sciezka": str(self.sciezka),
            "wpisy": total,
            "rozmiar_mb": round(self.sciezka.stat().st_size / 1_000_000, 2)
            if self.sciezka.exists()
            else 0,
        }

    def zamknij(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None
