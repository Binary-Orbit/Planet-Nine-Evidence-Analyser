import pytest

from planet_nine.conventions import FRAME_J2000_ECLIPTIC
from planet_nine.models import (
    SBDB_FIELD_ARGUMENT_PERIHELION,
    SBDB_FIELD_ASCENDING_NODE,
    SBDB_FIELD_ECCENTRICITY,
    SBDB_FIELD_EPOCH,
    SBDB_FIELD_FULL_NAME,
    SBDB_FIELD_INCLINATION,
    SBDB_FIELD_PERIHELION,
    SBDB_FIELD_SEMIMAJOR_AXIS,
    SBDB_FIELD_SPKID,
    from_sbdb_mapping,
    from_sbdb_row,
)


def _sample_sbdb_record(*, include_q: bool = True) -> dict[str, str | float]:
    record: dict[str, str | float] = {
        SBDB_FIELD_SPKID: "90377",
        SBDB_FIELD_FULL_NAME: "90377 Sedna",
        "pdes": "Sedna",
        SBDB_FIELD_SEMIMAJOR_AXIS: 525.6,
        SBDB_FIELD_ECCENTRICITY: 0.849,
        SBDB_FIELD_INCLINATION: 11.93,
        SBDB_FIELD_ASCENDING_NODE: 144.32,
        SBDB_FIELD_ARGUMENT_PERIHELION: 311.61,
        SBDB_FIELD_EPOCH: 2461000.5,
    }
    if include_q:
        record[SBDB_FIELD_PERIHELION] = 76.19
    return record


def test_from_sbdb_mapping_derives_q_when_missing():
    record = from_sbdb_mapping(_sample_sbdb_record(include_q=False))
    assert record.perihelion_au == pytest.approx(525.6 * (1.0 - 0.849), rel=1e-6)
    assert record.sbdb_perihelion_au is None


def test_from_sbdb_mapping_uses_sbdb_q_when_present():
    record = from_sbdb_mapping(_sample_sbdb_record(include_q=True))
    assert record.perihelion_au == pytest.approx(76.19)
    assert record.sbdb_perihelion_au == pytest.approx(76.19)


def test_longitude_of_perihelion_and_frame():
    record = from_sbdb_mapping(_sample_sbdb_record())
    assert record.longitude_of_perihelion_deg == pytest.approx(95.93, abs=0.01)
    assert record.reference_frame == FRAME_J2000_ECLIPTIC


def test_from_sbdb_row():
    fields = [
        SBDB_FIELD_SPKID,
        SBDB_FIELD_FULL_NAME,
        SBDB_FIELD_SEMIMAJOR_AXIS,
        SBDB_FIELD_ECCENTRICITY,
        SBDB_FIELD_INCLINATION,
        SBDB_FIELD_ASCENDING_NODE,
        SBDB_FIELD_ARGUMENT_PERIHELION,
        SBDB_FIELD_PERIHELION,
        SBDB_FIELD_EPOCH,
    ]
    values = ["90377", "90377 Sedna", 525.6, 0.849, 11.93, 144.32, 311.61, 76.19, 2461000.5]
    record = from_sbdb_row(fields, values)
    assert record.spkid == "90377"
    assert record.full_name == "90377 Sedna"


def test_to_api_dict_includes_derived_fields():
    record = from_sbdb_mapping(_sample_sbdb_record())
    api = record.to_api_dict()
    assert api["reference_frame"] == FRAME_J2000_ECLIPTIC
    assert "longitude_of_perihelion_deg" in api
    assert api["jpl_sbdb_url"].startswith("https://ssd.jpl.nasa.gov/tools/sbdb_lookup")


def test_designation_fallback_when_full_name_absent():
    record = from_sbdb_mapping(
        {
            SBDB_FIELD_SPKID: "225088",
            "pdes": "Gonggong",
            SBDB_FIELD_SEMIMAJOR_AXIS: 68.0,
            SBDB_FIELD_ECCENTRICITY: 0.58,
            SBDB_FIELD_INCLINATION: 30.5,
            SBDB_FIELD_ASCENDING_NODE: 94.0,
            SBDB_FIELD_ARGUMENT_PERIHELION: 207.0,
            SBDB_FIELD_EPOCH: 2461000.5,
        }
    )
    assert record.full_name == "Gonggong"


def test_rejects_unbound_orbit():
    data = _sample_sbdb_record(include_q=False)
    data[SBDB_FIELD_ECCENTRICITY] = 1.05
    with pytest.raises(ValueError, match="eccentricity"):
        from_sbdb_mapping(data)


def test_rejects_mismatched_row_length():
    with pytest.raises(ValueError, match="does not match"):
        from_sbdb_row(["a", "e"], [1.0])