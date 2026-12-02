from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from planet_nine.pipeline.paths import default_catalogue_db_path, resolve_data_root
from planet_nine.pipeline.store import CatalogueStore


def catalogue_db_path() -> Path:
    override = os.environ.get("PLANET_NINE_CATALOGUE_DB")
    if override:
        return Path(override).resolve()
    data_root = os.environ.get("PLANET_NINE_DATA_ROOT")
    return default_catalogue_db_path(data_root)


@lru_cache
def get_catalogue_store() -> CatalogueStore:
    store = CatalogueStore(catalogue_db_path())
    store.initialise()
    return store