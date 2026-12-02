"""SQLite persistence for validated TNO catalogue records."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from planet_nine.models import TnoRecord
from planet_nine.pipeline.filters import CataloguePreset, apply_preset
from planet_nine.pipeline.paths import default_catalogue_db_path

_SCHEMA_SQL = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")


class CatalogueStore:
    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path).resolve()
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> sqlite3.Connection:
        if self._conn is None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> CatalogueStore:
        self.connect()
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def initialise(self) -> None:
        conn = self.connect()
        conn.executescript(_SCHEMA_SQL)
        conn.commit()

    def upsert_records(self, records: list[TnoRecord]) -> int:
        if not records:
            return 0
        conn = self.connect()
        now = datetime.now(UTC).isoformat()
        rows = [_record_to_row(record, now) for record in records]
        conn.executemany(
            """
            INSERT INTO tno_objects (
                spkid, full_name, designation,
                semimajor_axis_au, eccentricity, inclination_deg,
                ascending_node_deg, argument_of_perihelion_deg,
                perihelion_au, longitude_of_perihelion_deg,
                epoch_jd, data_source, sbdb_perihelion_au, updated_at
            ) VALUES (
                :spkid, :full_name, :designation,
                :semimajor_axis_au, :eccentricity, :inclination_deg,
                :ascending_node_deg, :argument_of_perihelion_deg,
                :perihelion_au, :longitude_of_perihelion_deg,
                :epoch_jd, :data_source, :sbdb_perihelion_au, :updated_at
            )
            ON CONFLICT(spkid) DO UPDATE SET
                full_name = excluded.full_name,
                designation = excluded.designation,
                semimajor_axis_au = excluded.semimajor_axis_au,
                eccentricity = excluded.eccentricity,
                inclination_deg = excluded.inclination_deg,
                ascending_node_deg = excluded.ascending_node_deg,
                argument_of_perihelion_deg = excluded.argument_of_perihelion_deg,
                perihelion_au = excluded.perihelion_au,
                longitude_of_perihelion_deg = excluded.longitude_of_perihelion_deg,
                epoch_jd = excluded.epoch_jd,
                data_source = excluded.data_source,
                sbdb_perihelion_au = excluded.sbdb_perihelion_au,
                updated_at = excluded.updated_at
            """,
            rows,
        )
        conn.commit()
        return len(rows)

    def set_meta(self, key: str, value: str) -> None:
        conn = self.connect()
        conn.execute(
            """
            INSERT INTO catalogue_meta (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value),
        )
        conn.commit()

    def get_meta(self, key: str) -> str | None:
        conn = self.connect()
        row = conn.execute(
            "SELECT value FROM catalogue_meta WHERE key = ?",
            (key,),
        ).fetchone()
        return row["value"] if row else None

    def count(self) -> int:
        conn = self.connect()
        row = conn.execute("SELECT COUNT(*) AS n FROM tno_objects").fetchone()
        return int(row["n"])

    def get_by_spkid(self, spkid: str) -> TnoRecord | None:
        conn = self.connect()
        row = conn.execute(
            "SELECT * FROM tno_objects WHERE spkid = ?",
            (spkid,),
        ).fetchone()
        return _row_to_record(row) if row else None

    def list_records(
        self,
        *,
        min_a: float | None = None,
        min_q: float | None = None,
        preset: str | CataloguePreset | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[TnoRecord]:
        if limit < 1 or limit > 10_000:
            raise ValueError("limit must be between 1 and 10000")
        if offset < 0:
            raise ValueError("offset must be non-negative")

        clauses = ["1 = 1"]
        params: list[float | int] = []
        if min_a is not None:
            clauses.append("semimajor_axis_au > ?")
            params.append(min_a)
        if min_q is not None:
            clauses.append("perihelion_au > ?")
            params.append(min_q)

        sql = f"""
            SELECT * FROM tno_objects
            WHERE {" AND ".join(clauses)}
            ORDER BY semimajor_axis_au DESC, spkid
        """
        conn = self.connect()
        rows = conn.execute(sql, params).fetchall()
        records = [_row_to_record(row) for row in rows]

        if preset is not None:
            records = apply_preset(records, preset)

        return records[offset : offset + limit]


def open_default_store(data_root: Path | str | None = None) -> CatalogueStore:
    store = CatalogueStore(default_catalogue_db_path(data_root))
    store.initialise()
    return store


def _record_to_row(record: TnoRecord, updated_at: str) -> dict[str, object]:
    return {
        "spkid": record.spkid,
        "full_name": record.full_name,
        "designation": record.designation,
        "semimajor_axis_au": record.semimajor_axis_au,
        "eccentricity": record.eccentricity,
        "inclination_deg": record.inclination_deg,
        "ascending_node_deg": record.ascending_node_deg,
        "argument_of_perihelion_deg": record.argument_of_perihelion_deg,
        "perihelion_au": record.perihelion_au,
        "longitude_of_perihelion_deg": record.longitude_of_perihelion_deg,
        "epoch_jd": record.epoch_jd,
        "data_source": record.data_source,
        "sbdb_perihelion_au": record.sbdb_perihelion_au,
        "updated_at": updated_at,
    }


def _row_to_record(row: sqlite3.Row) -> TnoRecord:
    return TnoRecord(
        spkid=row["spkid"],
        full_name=row["full_name"],
        designation=row["designation"],
        semimajor_axis_au=row["semimajor_axis_au"],
        eccentricity=row["eccentricity"],
        inclination_deg=row["inclination_deg"],
        ascending_node_deg=row["ascending_node_deg"],
        argument_of_perihelion_deg=row["argument_of_perihelion_deg"],
        perihelion_au=row["perihelion_au"],
        epoch_jd=row["epoch_jd"],
        data_source=row["data_source"],
        sbdb_perihelion_au=row["sbdb_perihelion_au"],
    )