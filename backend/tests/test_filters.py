import json
from pathlib import Path

import pytest

from planet_nine.pipeline.filters import (
    PRESET_BATYGIN2016_STYLE,
    apply_preset,
    get_preset,
    record_matches_preset,
)
from planet_nine.pipeline.sbdb_client import build_request_url, parse_sbdb_response


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sbdb_query_sample.json"


@pytest.fixture
def catalogue_records():
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    result = parse_sbdb_response(payload, request_url=build_request_url({}))
    return result.to_records()


def test_get_preset_unknown():
    with pytest.raises(KeyError, match="unknown preset"):
        get_preset("not_a_preset")


def test_batygin_preset_excludes_gonggong(catalogue_records):
    assert record_matches_preset(catalogue_records[0], PRESET_BATYGIN2016_STYLE)
    assert not record_matches_preset(catalogue_records[1], PRESET_BATYGIN2016_STYLE)
    filtered = apply_preset(catalogue_records, PRESET_BATYGIN2016_STYLE)
    assert len(filtered) == 1
    assert filtered[0].spkid == "90377"


def test_preset_provenance_documented():
    preset = get_preset("batygin2016_style")
    assert "Batygin" in preset.provenance
    assert "data-provenance" in preset.provenance


def test_apply_preset_by_name(catalogue_records):
    filtered = apply_preset(catalogue_records, "trujillo2014_distant")
    # Gonggong has q < 30 au in the fixture; only Sedna meets q > 30 au.
    assert len(filtered) == 1
    assert filtered[0].spkid == "90377"