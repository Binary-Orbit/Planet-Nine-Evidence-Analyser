import pytest

from planet_nine.models import TnoRecord
from planet_nine.pipeline.validate import partition_valid_records, validate_record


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


def test_valid_record_has_no_issues():
    assert validate_record(_sedna()) == []


def test_epoch_out_of_range():
    record = _sedna().model_copy(update={"epoch_jd": 1_000_000.0})
    issues = validate_record(record)
    assert any(i.code == "epoch_out_of_range" for i in issues)


def test_perihelion_inconsistent():
    record = _sedna().model_copy(update={"perihelion_au": 100.0})
    issues = validate_record(record)
    assert any(i.code == "perihelion_inconsistent" for i in issues)


def test_partition_valid_records():
    good = _sedna()
    bad = good.model_copy(update={"perihelion_au": 10.0})
    valid, invalid = partition_valid_records([good, bad])
    assert len(valid) == 1
    assert valid[0].perihelion_au == pytest.approx(76.169231)
    assert len(invalid) == 1
    assert any(issue.code == "perihelion_inconsistent" for issue in invalid["90377"])