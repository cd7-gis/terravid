import sqlite3
import time
from datetime import datetime, timezone
import json
import secrets
from pathlib import Path


class StorageService:
    def __init__(self, path: Path):
        self.path = path

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as connection:
            connection.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            connection.execute("CREATE TABLE IF NOT EXISTS analysis_cache (cache_key TEXT PRIMARY KEY, created_at REAL NOT NULL, payload TEXT NOT NULL)")
            connection.execute("CREATE TABLE IF NOT EXISTS analysis_results (analysis_id TEXT PRIMARY KEY, parcela_id TEXT NOT NULL, created_at TEXT NOT NULL, expires_at TEXT NOT NULL, result_json TEXT NOT NULL, schema_version TEXT NOT NULL, status TEXT NOT NULL)")
            connection.execute("CREATE TABLE IF NOT EXISTS fire_analysis_results (fire_analysis_id TEXT PRIMARY KEY, parcela_id TEXT NOT NULL, parcel_version_id TEXT, created_at TEXT NOT NULL, result_json TEXT NOT NULL, status TEXT NOT NULL)")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_analysis_results_expiry ON analysis_results(expires_at)")
            connection.execute("CREATE TABLE IF NOT EXISTS parcels (parcel_id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, current_version_number INTEGER NOT NULL, status TEXT NOT NULL)")
            connection.execute("CREATE TABLE IF NOT EXISTS parcel_versions (version_id TEXT PRIMARY KEY, parcel_id TEXT NOT NULL, version_number INTEGER NOT NULL, geometry_json TEXT NOT NULL, crs TEXT NOT NULL, geometry_hash TEXT NOT NULL, area_hectares REAL NOT NULL, perimeter_m REAL NOT NULL, created_at TEXT NOT NULL, is_valid INTEGER NOT NULL, UNIQUE(parcel_id, version_number), FOREIGN KEY(parcel_id) REFERENCES parcels(parcel_id))")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_parcel_versions_parcel ON parcel_versions(parcel_id, version_number)")
            connection.execute("CREATE TABLE IF NOT EXISTS export_records (export_id TEXT PRIMARY KEY, analysis_id TEXT NOT NULL, format TEXT NOT NULL, indicator TEXT, status TEXT NOT NULL, created_at TEXT NOT NULL, expires_at TEXT NOT NULL, filename TEXT, mime_type TEXT, file_size INTEGER, checksum TEXT, error_message TEXT)")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_export_records_analysis ON export_records(analysis_id)")
            connection.execute("CREATE TABLE IF NOT EXISTS auditoria_llm (id TEXT PRIMARY KEY, parcela_id TEXT NOT NULL, fecha TEXT NOT NULL, prioridad_calculada TEXT NOT NULL, contexto_hechos_json TEXT NOT NULL, respuesta_intento_1 TEXT, validacion_intento_1 TEXT, respuesta_intento_2 TEXT, validacion_intento_2 TEXT, fallback_plantilla INTEGER NOT NULL, origen_final TEXT NOT NULL)")
            connection.execute("CREATE TABLE IF NOT EXISTS assistant_queries (query_id TEXT PRIMARY KEY, analysis_id TEXT NOT NULL, parcela_id TEXT NOT NULL, parcel_version_id TEXT, question TEXT NOT NULL, provider_requested TEXT NOT NULL, provider_used TEXT NOT NULL, call_status TEXT NOT NULL, validation_status TEXT NOT NULL, evidence_json TEXT NOT NULL, result_json TEXT NOT NULL, created_at TEXT NOT NULL, latency_ms INTEGER, provider_error TEXT)")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_assistant_queries_analysis ON assistant_queries(analysis_id, created_at)")
            columns = {row[1] for row in connection.execute("PRAGMA table_info(auditoria_llm)")}
            if "analysis_id" not in columns:
                connection.execute("ALTER TABLE auditoria_llm ADD COLUMN analysis_id TEXT")
            analysis_columns = {row[1] for row in connection.execute("PRAGMA table_info(analysis_results)")}
            if "parcel_version_id" not in analysis_columns:
                connection.execute("ALTER TABLE analysis_results ADD COLUMN parcel_version_id TEXT")
            if "geometry_hash" not in analysis_columns:
                connection.execute("ALTER TABLE analysis_results ADD COLUMN geometry_hash TEXT")
            assistant_columns = {row[1] for row in connection.execute("PRAGMA table_info(assistant_queries)")}
            if "provider_error" not in assistant_columns:
                connection.execute("ALTER TABLE assistant_queries ADD COLUMN provider_error TEXT")

    def put_analysis_result(self, analysis_id: str, parcela_id: str, result: dict, created_at: datetime,
                            expires_at: datetime, schema_version: str = "1", parcel_version_id: str | None = None,
                            geometry_hash: str | None = None) -> None:
        self.initialize()
        payload = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                "INSERT INTO analysis_results(analysis_id, parcela_id, created_at, expires_at, result_json, schema_version, status, parcel_version_id, geometry_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (analysis_id, parcela_id, created_at.astimezone(timezone.utc).isoformat(),
                 expires_at.astimezone(timezone.utc).isoformat(), payload, schema_version, "active", parcel_version_id, geometry_hash),
            )

    def get_analysis_result(self, analysis_id: str, now: datetime | None = None) -> tuple[str, dict | None]:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            row = connection.execute(
                "SELECT parcela_id, expires_at, result_json, schema_version, status, parcel_version_id, geometry_hash FROM analysis_results WHERE analysis_id = ?",
                (analysis_id,),
            ).fetchone()
        if row is None:
            return "not_found", None
        parcela_id, expires_at, payload, schema_version, status, parcel_version_id, geometry_hash = row
        if status != "active":
            return "unavailable", None
        try:
            expiry = datetime.fromisoformat(expires_at)
            current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
            if expiry <= current:
                return "expired", None
            result = json.loads(payload)
        except (ValueError, TypeError, json.JSONDecodeError):
            return "corrupt", None
        if not isinstance(result, dict) or schema_version != "1":
            return "incompatible", None
        return "ok", {"parcela_id": parcela_id, "result": result, "schema_version": schema_version,
                       "parcel_version_id": parcel_version_id, "geometry_hash": geometry_hash}

    def create_parcel_version(self, parcel_id: str, name: str, geometry_json: str, crs: str,
                              geometry_hash: str, area_hectares: float, perimeter_m: float,
                              now: datetime, expected_hash: str | None = None) -> dict:
        self.initialize()
        version_id = secrets.token_urlsafe(24)
        timestamp = now.astimezone(timezone.utc).isoformat()
        with sqlite3.connect(self.path) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute("SELECT current_version_number FROM parcels WHERE parcel_id = ?", (parcel_id,)).fetchone()
            if current is None:
                version_number = 1
                connection.execute("INSERT INTO parcels(parcel_id, name, created_at, updated_at, current_version_number, status) VALUES (?, ?, ?, ?, ?, ?)",
                                   (parcel_id, name, timestamp, timestamp, version_number, "active"))
            else:
                current_version = int(current[0])
                previous = connection.execute("SELECT geometry_hash FROM parcel_versions WHERE parcel_id = ? AND version_number = ?",
                                              (parcel_id, current_version)).fetchone()
                if previous and previous[0] == geometry_hash:
                    return self.get_parcel_version(parcel_id, current_version)
                if expected_hash is not None and previous and previous[0] != expected_hash:
                    raise ValueError("La parcela cambió mientras se guardaba la edición.")
                version_number = current_version + 1
                connection.execute("UPDATE parcels SET name = ?, updated_at = ?, current_version_number = ? WHERE parcel_id = ?",
                                   (name, timestamp, version_number, parcel_id))
            connection.execute("INSERT INTO parcel_versions(version_id, parcel_id, version_number, geometry_json, crs, geometry_hash, area_hectares, perimeter_m, created_at, is_valid) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                               (version_id, parcel_id, version_number, geometry_json, crs, geometry_hash, area_hectares, perimeter_m, timestamp, 1))
        return self.get_parcel_version(parcel_id, version_number)

    def get_parcel(self, parcel_id: str) -> dict | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            row = connection.execute("SELECT parcel_id, name, created_at, updated_at, current_version_number, status FROM parcels WHERE parcel_id = ?", (parcel_id,)).fetchone()
        if row is None:
            return None
        return dict(zip(("parcel_id", "name", "created_at", "updated_at", "current_version_number", "status"), row))

    def list_parcels(self) -> list[dict]:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            rows = connection.execute("SELECT parcel_id, name, created_at, updated_at, current_version_number, status FROM parcels ORDER BY updated_at DESC").fetchall()
        return [dict(zip(("parcel_id", "name", "created_at", "updated_at", "current_version_number", "status"), row)) for row in rows]

    def get_parcel_version(self, parcel_id: str, version_number: int) -> dict | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            row = connection.execute("SELECT version_id, parcel_id, version_number, geometry_json, crs, geometry_hash, area_hectares, perimeter_m, created_at, is_valid FROM parcel_versions WHERE parcel_id = ? AND version_number = ?", (parcel_id, version_number)).fetchone()
        if row is None:
            return None
        return dict(zip(("version_id", "parcel_id", "version_number", "geometry_json", "crs", "geometry_hash", "area_hectares", "perimeter_m", "created_at", "is_valid"), row))

    def get_parcel_version_by_id(self, version_id: str) -> dict | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            row = connection.execute("SELECT version_id, parcel_id, version_number, geometry_json, crs, geometry_hash, area_hectares, perimeter_m, created_at, is_valid FROM parcel_versions WHERE version_id = ?", (version_id,)).fetchone()
        if row is None:
            return None
        return dict(zip(("version_id", "parcel_id", "version_number", "geometry_json", "crs", "geometry_hash", "area_hectares", "perimeter_m", "created_at", "is_valid"), row))

    def put_fire_analysis(self, fire_analysis_id: str, parcela_id: str, parcel_version_id: str | None,
                          result: dict, created_at: datetime) -> None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            connection.execute("INSERT INTO fire_analysis_results(fire_analysis_id, parcela_id, parcel_version_id, created_at, result_json, status) VALUES (?, ?, ?, ?, ?, ?)",
                               (fire_analysis_id, parcela_id, parcel_version_id, created_at.astimezone(timezone.utc).isoformat(), json.dumps(result, ensure_ascii=False), "active"))

    def get_fire_analysis(self, fire_analysis_id: str) -> dict | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            row = connection.execute("SELECT fire_analysis_id, parcela_id, parcel_version_id, created_at, result_json, status FROM fire_analysis_results WHERE fire_analysis_id = ?", (fire_analysis_id,)).fetchone()
        if row is None:
            return None
        result = json.loads(row[4])
        return {"fire_analysis_id": row[0], "parcela_id": row[1], "parcel_version_id": row[2], "created_at": row[3], "result": result, "status": row[5]}

    def list_parcel_versions(self, parcel_id: str) -> list[dict]:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            rows = connection.execute("SELECT version_id, parcel_id, version_number, geometry_json, crs, geometry_hash, area_hectares, perimeter_m, created_at, is_valid FROM parcel_versions WHERE parcel_id = ? ORDER BY version_number", (parcel_id,)).fetchall()
        fields = ("version_id", "parcel_id", "version_number", "geometry_json", "crs", "geometry_hash", "area_hectares", "perimeter_m", "created_at", "is_valid")
        return [dict(zip(fields, row)) for row in rows]

    def delete_expired_analysis_results(self, now: datetime | None = None) -> int:
        self.initialize()
        current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
        with sqlite3.connect(self.path) as connection:
            cursor = connection.execute("DELETE FROM analysis_results WHERE expires_at <= ?", (current,))
            return cursor.rowcount

    def put_export_record(self, record: dict) -> None:
        self.initialize()
        fields = ("export_id", "analysis_id", "format", "indicator", "status", "created_at", "expires_at", "filename", "mime_type", "file_size", "checksum", "error_message")
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                "INSERT INTO export_records(export_id, analysis_id, format, indicator, status, created_at, expires_at, filename, mime_type, file_size, checksum, error_message) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                tuple(record.get(field) for field in fields),
            )

    def update_export_record(self, export_id: str, **updates) -> None:
        self.initialize()
        allowed = {"status", "filename", "mime_type", "file_size", "checksum", "error_message"}
        values = [(key, value) for key, value in updates.items() if key in allowed]
        if not values:
            return
        assignments = ", ".join(f"{key} = ?" for key, _ in values)
        with sqlite3.connect(self.path) as connection:
            connection.execute(f"UPDATE export_records SET {assignments} WHERE export_id = ?", tuple(value for _, value in values) + (export_id,))

    def get_export_record(self, export_id: str) -> dict | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            row = connection.execute("SELECT export_id, analysis_id, format, indicator, status, created_at, expires_at, filename, mime_type, file_size, checksum, error_message FROM export_records WHERE export_id = ?", (export_id,)).fetchone()
        if row is None:
            return None
        fields = ("export_id", "analysis_id", "format", "indicator", "status", "created_at", "expires_at", "filename", "mime_type", "file_size", "checksum", "error_message")
        return dict(zip(fields, row))

    def list_export_records(self, analysis_id: str) -> list[dict]:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            rows = connection.execute("SELECT export_id, analysis_id, format, indicator, status, created_at, expires_at, filename, mime_type, file_size, checksum, error_message FROM export_records WHERE analysis_id = ? ORDER BY created_at DESC", (analysis_id,)).fetchall()
        fields = ("export_id", "analysis_id", "format", "indicator", "status", "created_at", "expires_at", "filename", "mime_type", "file_size", "checksum", "error_message")
        return [dict(zip(fields, row)) for row in rows]

    def put_llm_audit(self, audit: dict) -> None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            connection.execute("INSERT INTO auditoria_llm(id, parcela_id, fecha, prioridad_calculada, contexto_hechos_json, respuesta_intento_1, validacion_intento_1, respuesta_intento_2, validacion_intento_2, fallback_plantilla, origen_final, analysis_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", tuple(audit.get(key) for key in ("id", "parcela_id", "fecha", "prioridad_calculada", "contexto_hechos_json", "respuesta_intento_1", "validacion_intento_1", "respuesta_intento_2", "validacion_intento_2", "fallback_plantilla", "origen_final", "analysis_id")))

    def get_llm_audit(self, audit_id: str) -> tuple | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            return connection.execute("SELECT id, parcela_id, prioridad_calculada, fallback_plantilla, origen_final, analysis_id FROM auditoria_llm WHERE id = ?", (audit_id,)).fetchone()

    def put_assistant_query(self, record: dict) -> None:
        self.initialize()
        fields = ("query_id", "analysis_id", "parcela_id", "parcel_version_id", "question", "provider_requested", "provider_used", "call_status", "validation_status", "evidence_json", "result_json", "created_at", "latency_ms", "provider_error")
        with sqlite3.connect(self.path) as connection:
            connection.execute("INSERT INTO assistant_queries(query_id, analysis_id, parcela_id, parcel_version_id, question, provider_requested, provider_used, call_status, validation_status, evidence_json, result_json, created_at, latency_ms, provider_error) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", tuple(record.get(field) for field in fields))

    def get_assistant_query(self, query_id: str) -> dict | None:
        self.initialize()
        with sqlite3.connect(self.path) as connection:
            row = connection.execute("SELECT query_id, analysis_id, parcela_id, parcel_version_id, question, provider_requested, provider_used, call_status, validation_status, evidence_json, result_json, created_at, latency_ms, provider_error FROM assistant_queries WHERE query_id = ?", (query_id,)).fetchone()
        if row is None:
            return None
        fields = ("query_id", "analysis_id", "parcela_id", "parcel_version_id", "question", "provider_requested", "provider_used", "call_status", "validation_status", "evidence_json", "result_json", "created_at", "latency_ms", "provider_error")
        record = dict(zip(fields, row))
        record["evidences_utilizadas"] = json.loads(record.pop("evidence_json"))
        record["result"] = json.loads(record.pop("result_json"))
        return record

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

