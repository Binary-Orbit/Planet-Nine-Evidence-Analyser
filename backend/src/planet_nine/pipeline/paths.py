"""Default locations for catalogue artefacts (repo `data/` or overrides)."""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_DATA_ROOT = Path("data")
DEFAULT_DB_RELATIVE = Path("snapshots/catalogue.db")
DEFAULT_MANIFEST_RELATIVE = Path("manifest.json")
DEFAULT_RAW_DIR_RELATIVE = Path("snapshots/raw")


def resolve_data_root(data_root: Path | str | None = None) -> Path:
    if data_root is not None:
        return Path(data_root).resolve()
    env = os.environ.get("PLANET_NINE_DATA_ROOT")
    if env:
        return Path(env).resolve()
    return DEFAULT_DATA_ROOT.resolve()


def default_catalogue_db_path(data_root: Path | str | None = None) -> Path:
    return resolve_data_root(data_root) / DEFAULT_DB_RELATIVE


def default_manifest_path(data_root: Path | str | None = None) -> Path:
    return resolve_data_root(data_root) / DEFAULT_MANIFEST_RELATIVE


def default_raw_snapshot_dir(data_root: Path | str | None = None) -> Path:
    return resolve_data_root(data_root) / DEFAULT_RAW_DIR_RELATIVE