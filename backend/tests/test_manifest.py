from pathlib import Path

from planet_nine.pipeline.manifest import (
    build_manifest,
    compute_records_content_hash,
    read_manifest,
    write_manifest,
)


def test_compute_records_content_hash_stable():
    h1 = compute_records_content_hash(["2", "1", "3"])
    h2 = compute_records_content_hash(["3", "2", "1"])
    assert h1 == h2
    assert len(h1) == 64


def test_write_and_read_manifest(tmp_path: Path):
    db = tmp_path / "catalogue.db"
    manifest = build_manifest(
        request_url="https://ssd-api.jpl.nasa.gov/sbdb_query.api?fields=spkid",
        query_params={"fields": "spkid"},
        record_count=2,
        valid_record_count=2,
        invalid_record_count=0,
        valid_spkids=["90377", "225088"],
        catalogue_db_path=db,
        raw_snapshot_path=tmp_path / "raw.json",
    )
    path = write_manifest(manifest, tmp_path / "manifest.json")
    loaded = read_manifest(path)
    assert loaded["schema_version"] == "1"
    assert loaded["valid_record_count"] == 2
    assert loaded["content_hash_sha256"] == compute_records_content_hash(["90377", "225088"])