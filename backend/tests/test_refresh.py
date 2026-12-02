import json
from pathlib import Path

from planet_nine.pipeline.manifest import read_manifest
from planet_nine.pipeline.refresh import refresh_catalogue
from planet_nine.pipeline.store import CatalogueStore

FIXTURE = Path(__file__).parent / "fixtures" / "sbdb_query_sample.json"


def test_refresh_from_fixture(tmp_path: Path):
    data_root = tmp_path / "data"
    result = refresh_catalogue(
        data_root=data_root,
        skip_network=True,
        fixture_path=FIXTURE,
    )
    assert result.valid_count == 2
    assert result.invalid_count == 0
    assert result.db_path.exists()
    assert result.manifest_path.exists()

    manifest = read_manifest(result.manifest_path)
    assert manifest["valid_record_count"] == 2

    with CatalogueStore(result.db_path) as store:
        assert store.count() == 2
        assert store.get_by_spkid("90377") is not None