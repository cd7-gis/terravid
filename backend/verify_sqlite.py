"""Diagnóstico de solo lectura para la SQLite canónica de TerraVida."""

import sqlite3

from config import Settings


def inspect_database() -> int:
    settings = Settings()
    path = settings.sqlite_file
    print(f"configured_path={settings.sqlite_path or '<default>'}")
    print(f"absolute_path={path}")
    print(f"exists={path.is_file()}")
    if not path.is_file():
        print("error=database file not found; no database was created")
        return 1
    print(f"size_bytes={path.stat().st_size}")
    try:
        with sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True) as connection:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            print(f"integrity_check={integrity}")
            tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            print(f"tables={','.join(tables)}")
            for table in tables:
                count = connection.execute(f' SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                print(f"rows.{table}={count}")
    except sqlite3.Error as error:
        print(f"error={type(error).__name__}: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(inspect_database())
