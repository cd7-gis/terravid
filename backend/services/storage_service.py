import sqlite3
import time
from pathlib import Path


class StorageService:
    def __init__(self, path: Path):
        self.path = path

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as connection:
            connection.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            connection.execute("CREATE TABLE IF NOT EXISTS analysis_cache (cache_key TEXT PRIMARY KEY, created_at REAL NOT NULL, payload TEXT NOT NULL)")
            connection.execute("CREATE TABLE IF NOT EXISTS auditoria_llm (id TEXT PRIMARY KEY, parcela_id TEXT NOT NULL, fecha TEXT NOT NULL, prioridad_calculada TEXT NOT NULL, contexto_hechos_json TEXT NOT NULL, respuesta_intento_1 TEXT, validacion_intento_1 TEXT, respuesta_intento_2 TEXT, validacion_intento_2 TEXT, fallback_plantilla INTEGER NOT NULL, origen_final TEXT NOT NULL)")

    def put_llm_audit(self, audit: dict) -> None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            connection.execute("INSERT INTO auditoria_llm(id, parcela_id, fecha, prioridad_calculada, contexto_hechos_json, respuesta_intento_1, validacion_intento_1, respuesta_intento_2, validacion_intento_2, fallback_plantilla, origen_final) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", tuple(audit[key] for key in ("id", "parcela_id", "fecha", "prioridad_calculada", "contexto_hechos_json", "respuesta_intento_1", "validacion_intento_1", "respuesta_intento_2", "validacion_intento_2", "fallback_plantilla", "origen_final")))

    def get_llm_audit(self, audit_id: str) -> tuple | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            return connection.execute("SELECT id, parcela_id, prioridad_calculada, fallback_plantilla, origen_final FROM auditoria_llm WHERE id = ?", (audit_id,)).fetchone()

    def get_cached_analysis(self, cache_key: str, ttl_seconds: int = 86_400) -> str | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            row = connection.execute("SELECT created_at, payload FROM analysis_cache WHERE cache_key = ?", (cache_key,)).fetchone()
        if not row:
            return None
        if time.time() - row[0] > ttl_seconds:
            self.delete_cached_analysis(cache_key)
            return None
        return row[1]

    def put_cached_analysis(self, cache_key: str, payload: str) -> None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            connection.execute("INSERT OR REPLACE INTO analysis_cache(cache_key, created_at, payload) VALUES (?, ?, ?)", (cache_key, time.time(), payload))

    def delete_cached_analysis(self, cache_key: str) -> None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            connection.execute("DELETE FROM analysis_cache WHERE cache_key = ?", (cache_key,))

    def is_available(self) -> bool:
        try:
            self.initialize()
            return True
        except (OSError, sqlite3.Error):
            return False

    def put_metadata(self, key: str, value: str) -> None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                "INSERT INTO metadata(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )

    def get_metadata(self, key: str) -> str | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            row = connection.execute("SELECT value FROM metadata WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def delete_metadata(self, key: str) -> None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            connection.execute("DELETE FROM metadata WHERE key = ?", (key,))

