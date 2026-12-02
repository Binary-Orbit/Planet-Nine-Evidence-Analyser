"""Snapshot manifest for reproducible catalogue refreshes."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from importlib.metadata import PackageNotFoundError, version

from planet_nine.pipeline.paths import default_manifest_path


@dataclass(frozen=True)
class SnapshotManifest:
    schema_version: str
    fetched_at_utc: str
    request_url: str
    query_params: dict[str, str]
    record_count: int
    valid_record_count: int
    invalid_record_count: int
    content_hash_sha256: str
    catalogue_db_path: str
    raw_snapshot_path: str | None
    package_version: str
    python_version: str
    platform: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "fetched_at_utc": self.fetched_at_utc,
            "request_url": self.request_url,
            "query_params": self.query_params,
            "record_count": self.record_count,
            "valid_record_count": self.valid_record_count,
            "invalid_record_count": self.invalid_record_count,
            "content_hash_sha256": self.content_hash_sha256,
            "catalogue_db_path": self.catalogue_db_path,
            "raw_snapshot_path": self.raw_snapshot_path,
            "tool_versions": {
                "planet_nine_evidence_analyser": self.package_version,
                "python": self.python_version,
                "platform": self.platform,
            },
        }


MANIFEST_SCHEMA_VERSION = "1"


def compute_records_content_hash(spkids: list[str]) -> str:
    """Stable hash over sorted SPK-IDs included in the valid catalogue."""
    payload = json.dumps(sorted(spkids), separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def package_version_string() -> str:
    try:
        return version("planet-nine-evidence-analyser")
    except PackageNotFoundError:
        return "0.0.0+local"


def build_manifest(
    *,
    request_url: str,
    query_params: dict[str, str],
    record_count: int,
    valid_record_count: int,
    invalid_record_count: int,
    valid_spkids: list[str],
    catalogue_db_path: Path,
    raw_snapshot_path: Path | None,
    fetched_at: datetime | None = None,
) -> SnapshotManifest:
    fetched = fetched_at or datetime.now(UTC)
    return SnapshotManifest(
        schema_version=MANIFEST_SCHEMA_VERSION,
        fetched_at_utc=fetched.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        request_url=request_url,
        query_params=dict(query_params),
        record_count=record_count,
        valid_record_count=valid_record_count,
        invalid_record_count=invalid_record_count,
        content_hash_sha256=compute_records_content_hash(valid_spkids),
        catalogue_db_path=str(catalogue_db_path.resolve()),
        raw_snapshot_path=str(raw_snapshot_path.resolve()) if raw_snapshot_path else None,
        package_version=package_version_string(),
        python_version=sys.version.split()[0],
        platform=platform.platform(),
    )


def write_manifest(manifest: SnapshotManifest, path: Path | None = None) -> Path:
    out = (path or default_manifest_path()).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest.to_dict(), indent=2), encoding="utf-8")
    return out


def read_manifest(path: Path | None = None) -> dict[str, Any]:
    manifest_path = (path or default_manifest_path()).resolve()
    return json.loads(manifest_path.read_text(encoding="utf-8"))