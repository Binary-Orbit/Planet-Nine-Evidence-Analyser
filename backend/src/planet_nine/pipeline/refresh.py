"""
Fetch SBDB data, validate, persist, and write manifest.

Run from repository root so default paths resolve to `./data/`.
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from planet_nine.pipeline.manifest import build_manifest, write_manifest
from planet_nine.pipeline.paths import (
    default_catalogue_db_path,
    default_manifest_path,
    default_raw_snapshot_dir,
    resolve_data_root,
)
from planet_nine.pipeline.sbdb_client import (
    SbdbClient,
    SbdbQueryResult,
    build_catalogue_query_params,
    build_request_url,
    parse_sbdb_response,
)
from planet_nine.pipeline.store import CatalogueStore
from planet_nine.pipeline.validate import partition_valid_records

logger = logging.getLogger(__name__)

# Trans-Neptunian asteroids with perihelia beyond Neptune (q > 30 au).
# Orbit class TNO: a > 30.1 au per JPL SBDB definitions.
DEFAULT_SBDB_FILTERS: dict[str, str] = {
    "sb-kind": "a",
    "sb-class": "TNO",
    "sb-cdata": json.dumps({"AND": ["q|GT|30"]}, separators=(",", ":")),
}

DEFAULT_PAGE_SIZE = 500


@dataclass(frozen=True)
class RefreshResult:
    valid_count: int
    invalid_count: int
    total_fetched: int
    manifest_path: Path
    db_path: Path
    raw_path: Path | None
    request_url: str


def fetch_all_pages(
    client: SbdbClient,
    *,
    sbdb_filters: dict[str, str],
    page_size: int = DEFAULT_PAGE_SIZE,
) -> tuple[SbdbQueryResult, list]:
    """Page through SBDB Query results when the match count exceeds one page."""
    from planet_nine.models import TnoRecord

    all_data: list = []
    fields: list[str] | None = None
    total_count = 0
    first_url = ""
    offset = 0

    while True:
        params = build_catalogue_query_params(
            sbdb_filters=sbdb_filters,
            limit=page_size,
            limit_from=offset,
        )
        request_url = build_request_url(params)
        if offset == 0:
            first_url = request_url

        result = client.query(params)
        if fields is None:
            fields = result.fields
            total_count = result.count

        if not result.data:
            break

        all_data.extend(result.data)
        offset += len(result.data)

        if len(all_data) >= total_count or len(result.data) < page_size:
            break

    if fields is None:
        fields = []
        total_count = 0

    raw_payload = {
        "count": total_count,
        "fields": fields,
        "data": all_data,
        "pages_fetched": (offset + page_size - 1) // page_size if page_size else 0,
    }
    merged = parse_sbdb_response(raw_payload, request_url=first_url or build_request_url({}))
    records: list[TnoRecord] = merged.to_records()
    return merged, records


def refresh_catalogue(
    *,
    data_root: Path | None = None,
    sbdb_filters: dict[str, str] | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,
    client: SbdbClient | None = None,
    skip_network: bool = False,
    fixture_path: Path | None = None,
) -> RefreshResult:
    root = resolve_data_root(data_root)
    db_path = default_catalogue_db_path(root)
    manifest_path = default_manifest_path(root)
    raw_dir = default_raw_snapshot_dir(root)
    filters = dict(sbdb_filters or DEFAULT_SBDB_FILTERS)

    owns_client = client is None
    sbdb = client or SbdbClient()

    try:
        if skip_network:
            if fixture_path is None:
                raise ValueError("skip_network requires fixture_path")
            payload = json.loads(fixture_path.read_text(encoding="utf-8"))
            request_url = build_request_url(build_catalogue_query_params(sbdb_filters=filters))
            query_result = parse_sbdb_response(payload, request_url=request_url)
            records = query_result.to_records()
            total_count = query_result.count
        else:
            query_result, records = fetch_all_pages(
                sbdb, sbdb_filters=filters, page_size=page_size
            )
            total_count = query_result.count

        valid, invalid = partition_valid_records(records)

        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        raw_path: Path | None = None
        if not skip_network:
            raw_path = raw_dir / f"sbdb_{timestamp}.json"
            sbdb.save_raw_response(query_result, raw_path)

        with CatalogueStore(db_path) as store:
            store.initialise()
            store.upsert_records(valid)
            store.set_meta("last_refresh_utc", datetime.now(UTC).isoformat())
            store.set_meta("sbdb_request_url", query_result.request_url)

        manifest = build_manifest(
            request_url=query_result.request_url,
            query_params=build_catalogue_query_params(sbdb_filters=filters),
            record_count=total_count,
            valid_record_count=len(valid),
            invalid_record_count=len(invalid),
            valid_spkids=[r.spkid for r in valid],
            catalogue_db_path=db_path,
            raw_snapshot_path=raw_path,
        )
        written_manifest = write_manifest(manifest, manifest_path)

        logger.info(
            "Catalogue refresh complete: %s valid, %s invalid",
            len(valid),
            len(invalid),
        )

        return RefreshResult(
            valid_count=len(valid),
            invalid_count=len(invalid),
            total_fetched=total_count,
            manifest_path=written_manifest,
            db_path=db_path,
            raw_path=raw_path,
            request_url=query_result.request_url,
        )
    finally:
        if owns_client:
            sbdb.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Refresh the local TNO catalogue from JPL SBDB.",
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=None,
        help="Root data directory (default: ./data or PLANET_NINE_DATA_ROOT)",
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=DEFAULT_PAGE_SIZE,
        help="SBDB page size when paging results",
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        default=None,
        help="Use a local SBDB JSON fixture instead of the network (for testing)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable info logging",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(message)s",
    )

    result = refresh_catalogue(
        data_root=args.data_root,
        page_size=args.page_size,
        skip_network=args.fixture is not None,
        fixture_path=args.fixture,
    )
    print(
        f"Wrote {result.valid_count} records to {result.db_path} "
        f"({result.invalid_count} invalid). Manifest: {result.manifest_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())