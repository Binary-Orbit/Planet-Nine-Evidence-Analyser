import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from planet_nine import FRAME_J2000_ECLIPTIC
from planet_nine.pipeline.refresh import refresh_catalogue
from planet_nine_api.deps import get_catalogue_store
from planet_nine_api.main import app

FIXTURE = Path(__file__).parent / "fixtures" / "sbdb_query_sample.json"


@pytest.fixture
def catalogue_client(tmp_path: Path):
    data_root = tmp_path / "data"
    refresh_catalogue(
        data_root=data_root,
        skip_network=True,
        fixture_path=FIXTURE,
    )
    db_path = data_root / "snapshots" / "catalogue.db"
    os.environ["PLANET_NINE_CATALOGUE_DB"] = str(db_path)
    os.environ["PLANET_NINE_DATA_ROOT"] = str(data_root)
    get_catalogue_store.cache_clear()

    with TestClient(app) as client:
        yield client

    get_catalogue_store.cache_clear()
    os.environ.pop("PLANET_NINE_CATALOGUE_DB", None)
    os.environ.pop("PLANET_NINE_DATA_ROOT", None)


def test_list_objects(catalogue_client: TestClient):
    response = catalogue_client.get("/objects?min_a=150")
    assert response.status_code == 200
    body = response.json()
    assert body["reference_frame"] == FRAME_J2000_ECLIPTIC
    assert body["count"] == 1
    assert body["objects"][0]["spkid"] == "90377"
    assert "jpl_sbdb_url" in body["objects"][0]


def test_list_objects_with_preset(catalogue_client: TestClient):
    response = catalogue_client.get("/objects?preset=batygin2016_style")
    assert response.status_code == 200
    body = response.json()
    assert body["preset"]["name"] == "batygin2016_style"
    assert body["count"] == 1


def test_get_object(catalogue_client: TestClient):
    response = catalogue_client.get("/objects/90377")
    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "90377 Sedna"
    assert body["reference_frame"] == FRAME_J2000_ECLIPTIC


def test_get_object_not_found(catalogue_client: TestClient):
    response = catalogue_client.get("/objects/999999")
    assert response.status_code == 404


def test_unknown_preset(catalogue_client: TestClient):
    response = catalogue_client.get("/objects?preset=not_real")
    assert response.status_code == 400


def test_list_presets(catalogue_client: TestClient):
    response = catalogue_client.get("/objects/presets")
    assert response.status_code == 200
    names = {p["name"] for p in response.json()["presets"]}
    assert "batygin2016_style" in names