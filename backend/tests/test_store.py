import pytest

from planet_nine.models import TnoRecord
from planet_nine.pipeline.filters import PRESET_BATYGIN2016_STYLE
from planet_nine.pipeline.store import CatalogueStore


def _sedna() -> TnoRecord:
    return TnoRecord(
        spkid="90377",
        full_name="90377 Sedna",
        designation="Sedna",
        semimajor_axis_au=525.594957,
        eccentricity=0.855086,
        inclination_deg=11.924290,
        ascending_node_deg=144.323600,
        argument_of_perihelion_deg=311.613170,
        perihelion_au=76.169231,
        epoch_jd=2461000.5,
        sbdb_perihelion_au=76.169231,
    )


def _gonggong() -> TnoRecord:
    return TnoRecord(
        spkid="225088",
        full_name="225088 Gonggong",
        designation="Gonggong",
        semimajor_axis_au=68.461490,
        eccentricity=0.584750,
        inclination_deg=30.469500,
        ascending_node_deg=93.971570,
        argument_of_perihelion_deg=206.992980,
        perihelion_au=28.427712,
        epoch_jd=2461000.5,
        sbdb_perihelion_au=28.427712,
    )


def test_store_round_trip(tmp_path):
    db = tmp_path / "catalogue.db"
    with CatalogueStore(db) as store:
        store.initialise()
        store.upsert_records([_sedna(), _gonggong()])
        assert store.count() == 2
        fetched = store.get_by_spkid("90377")
        assert fetched is not None
        assert fetched.full_name == "90377 Sedna"
        assert fetched.longitude_of_perihelion_deg == pytest.approx(
            _sedna().longitude_of_perihelion_deg
        )


def test_store_list_filters(tmp_path):
    db = tmp_path / "catalogue.db"
    with CatalogueStore(db) as store:
        store.initialise()
        store.upsert_records([_sedna(), _gonggong()])
        distant = store.list_records(min_a=150.0)
        assert len(distant) == 1
        preset_only = store.list_records(preset=PRESET_BATYGIN2016_STYLE)
        assert len(preset_only) == 1
        assert preset_only[0].spkid == "90377"


def test_store_upsert_updates_existing(tmp_path):
    db = tmp_path / "catalogue.db"
    with CatalogueStore(db) as store:
        store.initialise()
        store.upsert_records([_gonggong()])
        updated = _gonggong().model_copy(update={"full_name": "225088 Gonggong (updated)"})
        store.upsert_records([updated])
        assert store.count() == 1
        row = store.get_by_spkid("225088")
        assert row is not None
        assert "updated" in row.full_name