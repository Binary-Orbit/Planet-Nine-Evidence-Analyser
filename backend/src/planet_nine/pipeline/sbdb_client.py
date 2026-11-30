"""
HTTP client for the JPL SBDB Query API.

API reference: https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx

from planet_nine.models import TnoRecord, from_sbdb_row

logger = logging.getLogger(__name__)

SBDB_QUERY_API_URL = "https://ssd-api.jpl.nasa.gov/sbdb_query.api"

CATALOGUE_FIELD_LIST: tuple[str, ...] = (
    "spkid",
    "full_name",
    "pdes",
    "epoch",
    "a",
    "e",
    "q",
    "i",
    "om",
    "w",
)

DEFAULT_MIN_INTERVAL_S = 0.35
DEFAULT_MAX_RETRIES = 3
DEFAULT_TIMEOUT_S = 120.0
RETRYABLE_STATUS_CODES = frozenset({500, 502, 503, 504})


@dataclass(frozen=True)
class SbdbQueryResult:
    """Parsed SBDB Query API response."""

    count: int
    fields: list[str]
    data: list[list[Any]]
    raw: dict[str, Any]
    request_url: str

    def to_records(self) -> list[TnoRecord]:
        records: list[TnoRecord] = []
        for row in self.data:
            records.append(from_sbdb_row(self.fields, row))
        return records


def build_catalogue_query_params(
    *,
    sbdb_filters: dict[str, str | int | float | bool] | None = None,
    limit: int | None = None,
    limit_from: int | None = None,
    fields: tuple[str, ...] = CATALOGUE_FIELD_LIST,
) -> dict[str, str]:
    """Build query parameters for a catalogue-style SBDB request."""
    params: dict[str, str] = {
        "fields": ",".join(fields),
        "full-prec": "1",
    }
    if limit is not None:
        if limit < 1:
            raise ValueError("limit must be at least 1")
        params["limit"] = str(limit)
    if limit_from is not None:
        if limit is None:
            raise ValueError("limit_from requires limit")
        if limit_from < 0:
            raise ValueError("limit_from must be non-negative")
        params["limit-from"] = str(limit_from)
    if sbdb_filters:
        for key, value in sbdb_filters.items():
            params[key] = str(value)
    return params


def build_request_url(
    params: dict[str, str],
    *,
    base_url: str = SBDB_QUERY_API_URL,
) -> str:
    return f"{base_url}?{urlencode(params)}"


def parse_sbdb_response(
    payload: dict[str, Any],
    *,
    request_url: str,
) -> SbdbQueryResult:
    if "error" in payload:
        raise ValueError(f"SBDB API error: {payload['error']!r}")

    fields = payload.get("fields")
    data = payload.get("data")
    if fields is None or data is None:
        raise ValueError("SBDB response missing fields and/or data arrays")

    count = int(payload.get("count", len(data)))
    return SbdbQueryResult(
        count=count,
        fields=list(fields),
        data=list(data),
        raw=payload,
        request_url=request_url,
    )


class SbdbClient:
    """Fetch small-body catalogues from the SBDB Query API."""

    def __init__(
        self,
        *,
        client: httpx.Client | None = None,
        base_url: str = SBDB_QUERY_API_URL,
        min_interval_s: float = DEFAULT_MIN_INTERVAL_S,
        max_retries: int = DEFAULT_MAX_RETRIES,
        timeout_s: float = DEFAULT_TIMEOUT_S,
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout_s)
        self._base_url = base_url
        self._min_interval_s = min_interval_s
        self._max_retries = max_retries
        self._last_request_at: float | None = None

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> SbdbClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def query(self, params: dict[str, str]) -> SbdbQueryResult:
        request_url = build_request_url(params, base_url=self._base_url)
        response = self._get_with_retries(request_url)
        try:
            payload = response.json()
        except json.JSONDecodeError as exc:
            raise ValueError("SBDB response is not valid JSON") from exc
        return parse_sbdb_response(payload, request_url=request_url)

    def query_to_records(self, params: dict[str, str]) -> tuple[SbdbQueryResult, list[TnoRecord]]:
        result = self.query(params)
        return result, result.to_records()

    def save_raw_response(self, result: SbdbQueryResult, path: Path) -> Path:
        """Write the raw SBDB JSON payload (typically under data/snapshots/raw/)."""
        path = path.resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result.raw, indent=2), encoding="utf-8")
        logger.info("Wrote raw SBDB response to %s", path)
        return path

    def _respect_rate_limit(self) -> None:
        if self._last_request_at is None:
            return
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self._min_interval_s:
            time.sleep(self._min_interval_s - elapsed)

    def _backoff(self, attempt: int, reason: str) -> None:
        delay = min(2.0**attempt * self._min_interval_s, 30.0)
        logger.warning("SBDB retry in %.1fs (%s)", delay, reason)
        time.sleep(delay)

    def _record_request(self) -> None:
        self._last_request_at = time.monotonic()

    def _get_with_retries(self, url: str) -> httpx.Response:
        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            self._respect_rate_limit()
            try:
                response = self._client.get(url)
                self._record_request()
            except httpx.RequestError as exc:
                last_error = exc
                if attempt >= self._max_retries:
                    raise
                self._backoff(attempt, f"request error: {exc}")
                continue

            if response.status_code == 200:
                return response

            if response.status_code in RETRYABLE_STATUS_CODES and attempt < self._max_retries:
                self._backoff(attempt, f"HTTP {response.status_code}")
                continue

            response.raise_for_status()

        assert last_error is not None
        raise last_error