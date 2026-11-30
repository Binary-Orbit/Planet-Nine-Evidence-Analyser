"""Catalogue record validation after SBDB normalisation."""

from __future__ import annotations

from dataclasses import dataclass

from planet_nine.conventions import perihelion_distance_au
from planet_nine.models import TnoRecord

# Tolerance when comparing SBDB perihelion to a(1-e) at reduced API precision.
Q_AE_REL_TOLERANCE = 1e-4

MIN_EPOCH_JD = 2_400_000.5
MAX_EPOCH_JD = 2_500_000.5


@dataclass(frozen=True)
class RecordValidationIssue:
    code: str
    message: str
    spkid: str


def validate_record(record: TnoRecord) -> list[RecordValidationIssue]:
    """Return validation issues for a normalised record (empty if acceptable)."""
    issues: list[RecordValidationIssue] = []
    spkid = record.spkid

    if not (MIN_EPOCH_JD <= record.epoch_jd <= MAX_EPOCH_JD):
        issues.append(
            RecordValidationIssue(
                code="epoch_out_of_range",
                message=f"epoch {record.epoch_jd} outside expected Julian date range",
                spkid=spkid,
            )
        )

    if record.inclination_deg > 180.0:
        issues.append(
            RecordValidationIssue(
                code="inclination_out_of_range",
                message="inclination must not exceed 180 degrees",
                spkid=spkid,
            )
        )

    expected_q = perihelion_distance_au(record.semimajor_axis_au, record.eccentricity)
    if abs(record.perihelion_au - expected_q) / max(expected_q, 1e-9) > Q_AE_REL_TOLERANCE:
        issues.append(
            RecordValidationIssue(
                code="perihelion_inconsistent",
                message=(
                    f"perihelion {record.perihelion_au:.6g} au inconsistent with "
                    f"a={record.semimajor_axis_au:.6g} and e={record.eccentricity:.6g}"
                ),
                spkid=spkid,
            )
        )

    if record.sbdb_perihelion_au is not None:
        delta = abs(record.sbdb_perihelion_au - record.perihelion_au)
        if delta > max(1e-6, Q_AE_REL_TOLERANCE * record.perihelion_au):
            issues.append(
                RecordValidationIssue(
                    code="sbdb_q_mismatch",
                    message="SBDB q field disagrees with derived perihelion",
                    spkid=spkid,
                )
            )

    return issues


def partition_valid_records(
    records: list[TnoRecord],
) -> tuple[list[TnoRecord], dict[str, list[RecordValidationIssue]]]:
    """Split records into valid catalogue entries and grouped validation issues."""
    valid: list[TnoRecord] = []
    invalid: dict[str, list[RecordValidationIssue]] = {}
    for record in records:
        issues = validate_record(record)
        if issues:
            invalid[record.spkid] = issues
        else:
            valid.append(record)
    return valid, invalid