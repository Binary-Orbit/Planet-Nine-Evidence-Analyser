import json
from pathlib import Path

import httpx
import pytest

from planet_nine.pipeline.sbdb_client import (
    SBDB_QUERY_API_URL,
    SbdbClient,
    build_catalogue_query_params,
    build_request_url,
    parse_sbdb_response,
)


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sbdb_query_sample.json"


@pytest.fixture
def sample_payload() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def test_build_catalogue_query_params_requires_limit_for_limit_from():
    with pytest.raises(ValueError, match="limit_from requires limit"):
        build_catalogue_query_params(limit_from=10)


def test_build_request_url_includes_fields():
    params = build_catalogue_query_params(limit=5, sbdb_filters={"sb-elem": "1"})
    url = build_request_url(params)
    assert url.startswith(SBDB_QUERY_API_URL)
    assert "fields=spkid%2Cfull_name" in url or "fields=spkid" in url
    assert "limit=5" in url


def test_parse_sbdb_response(sample_payload: dict):
    url = build_request_url(build_catalogue_query_params(limit=2))
    result = parse_sbdb_response(sample_payload, request_url=url)
    assert result.count == 2
    assert len(result.data) == 2
    records = result.to_records()
    assert records[0].full_name == "90377 Sedna"
    assert records[1].designation == "Gonggong"


def test_sbdb_client_query_with_mock_transport(sample_payload: dict):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert SBDB_QUERY_API_URL in str(request.url)
        return httpx.Response(200, json=sample_payload)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as http_client:
        with SbdbClient(client=http_client, min_interval_s=0) as sbdb:
            params = build_catalogue_query_params(limit=2)
            result, records = sbdb.query_to_records(params)
    assert len(records) == 2
    assert "fields=" in result.request_url


def test_sbdb_client_retries_on_503(sample_payload: dict):
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        if attempts["n"] == 1:
            return httpx.Response(503)
        return httpx.Response(200, json=sample_payload)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as http_client:
        with SbdbClient(client=http_client, min_interval_s=0, max_retries=2) as sbdb:
            result = sbdb.query(build_catalogue_query_params(limit=2))
    assert attempts["n"] == 2
    assert result.count == 2


def test_save_raw_response(tmp_path: Path, sample_payload: dict):
    url = build_request_url(build_catalogue_query_params(limit=2))
    result = parse_sbdb_response(sample_payload, request_url=url)
    with httpx.Client() as http_client:
        with SbdbClient(client=http_client, min_interval_s=0) as sbdb:
            out = sbdb.save_raw_response(result, tmp_path / "raw" / "sbdb_test.json")
    assert out.exists()
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["count"] == 2


def test_parse_sbdb_response_raises_on_error_key():
    with pytest.raises(ValueError, match="SBDB API error"):
        parse_sbdb_response({"error": "bad query"}, request_url="http://example")