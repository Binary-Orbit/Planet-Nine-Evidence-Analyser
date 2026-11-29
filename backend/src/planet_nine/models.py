"""
Normalised trans-Neptunian object records aligned with JPL SBDB element names.

SBDB Query API rows use short keys documented at https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from pydantic import BaseModel, Field, computed_field, field_validator, model_validator

from planet_nine.conventions import (
    FRAME_J2000_ECLIPTIC,
    longitude_of_perihelion_deg,
    perihelion_distance_au,
)

# JPL SBDB Query API field keys (short names returned in the `fields` list).
SBDB_FIELD_SPKID = "spkid"
SBDB_FIELD_FULL_NAME = "full_name"
SBDB_FIELD_DESIGNATION = "pdes"
SBDB_FIELD_SEMIMAJOR_AXIS = "a"
SBDB_FIELD_ECCENTRICITY = "e"
SBDB_FIELD_INCLINATION = "i"
SBDB_FIELD_ASCENDING_NODE = "om"
SBDB_FIELD_ARGUMENT_PERIHELION = "w"
SBDB_FIELD_PERIHELION = "q"
SBDB_FIELD_EPOCH = "epoch"

SBDB_ELEMENT_FIELDS = frozenset(
    {
        SBDB_FIELD_SEMIMAJOR_AXIS,
        SBDB_FIELD_ECCENTRICITY,
        SBDB_FIELD_INCLINATION,
        SBDB_FIELD_ASCENDING_NODE,
        SBDB_FIELD_ARGUMENT_PERIHELION,
        SBDB_FIELD_PERIHELION,
        SBDB_FIELD_EPOCH,
    }
)

DATA_SOURCE_JPL_SBDB = "JPL SBDB"


def _coerce_float(value: Any, field_name: str) -> float:
    if value is None or value == "":
        raise ValueError(f"missing numeric value for {field_name}")
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid numeric value for {field_name}: {value!r}") from exc


def _coerce_optional_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _coerce_str(value: Any, field_name: str) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValueError(f"missing value for {field_name}")
    return str(value).strip()


class TnoRecord(BaseModel):
    """Heliocentric osculating elements in the J2000 ecliptic frame (SBDB convention)."""

    model_config = {"frozen": True}

    spkid: str
    full_name: str
    designation: str | None = None
    semimajor_axis_au: float = Field(gt=0, description="a, au")
    eccentricity: float = Field(ge=0)
    inclination_deg: float = Field(ge=0, le=180, description="i, degrees J2000 ecliptic")
    ascending_node_deg: float = Field(description="om (Omega), degrees")
    argument_of_perihelion_deg: float = Field(description="w (omega), degrees")
    perihelion_au: float = Field(gt=0, description="q, au")
    epoch_jd: float = Field(description="Epoch of osculating elements, Julian date")
    data_source: str = DATA_SOURCE_JPL_SBDB
    sbdb_perihelion_au: float | None = Field(
        default=None,
        description="q as returned by SBDB when present (for cross-check in validation phase)",
    )

    @field_validator("spkid", mode="before")
    @classmethod
    def _spkid_as_str(cls, value: Any) -> str:
        return _coerce_str(value, "spkid")

    @field_validator("full_name", mode="before")
    @classmethod
    def _full_name_str(cls, value: Any) -> str:
        return _coerce_str(value, "full_name")

    @model_validator(mode="after")
    def _bound_orbit(self) -> TnoRecord:
        if self.eccentricity >= 1.0:
            raise ValueError("eccentricity must be less than 1 for a bound Keplerian orbit")
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def reference_frame(self) -> str:
        return FRAME_J2000_ECLIPTIC

    @computed_field  # type: ignore[prop-decorator]
    @property
    def longitude_of_perihelion_deg(self) -> float:
        return longitude_of_perihelion_deg(
            self.argument_of_perihelion_deg,
            self.ascending_node_deg,
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def jpl_sbdb_url(self) -> str:
        return f"https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html#/?sstr={self.spkid}"

    def to_api_dict(self) -> dict[str, Any]:
        """Serialisation shape for HTTP responses in later API commits."""
        payload = self.model_dump(mode="json")
        payload["reference_frame"] = self.reference_frame
        payload["longitude_of_perihelion_deg"] = self.longitude_of_perihelion_deg
        payload["jpl_sbdb_url"] = self.jpl_sbdb_url
        return payload


def _row_to_mapping(fields: Sequence[str], values: Sequence[Any]) -> dict[str, Any]:
    if len(fields) != len(values):
        raise ValueError(
            f"SBDB row length {len(values)} does not match fields length {len(fields)}"
        )
    return dict(zip(fields, values, strict=False))


def from_sbdb_mapping(record: Mapping[str, Any]) -> TnoRecord:
    """Build a record from a string-keyed SBDB row (field names as returned by the API)."""
    full_name = record.get(SBDB_FIELD_FULL_NAME) or record.get(SBDB_FIELD_DESIGNATION)
    if full_name is None:
        raise ValueError("SBDB row must include full_name or pdes")

    a = _coerce_float(record.get(SBDB_FIELD_SEMIMAJOR_AXIS), "a")
    e = _coerce_float(record.get(SBDB_FIELD_ECCENTRICITY), "e")
    if e >= 1.0:
        raise ValueError("eccentricity must be less than 1 for a bound Keplerian orbit")
    q_sbdb = _coerce_optional_float(record.get(SBDB_FIELD_PERIHELION))
    q = q_sbdb if q_sbdb is not None else perihelion_distance_au(a, e)

    spkid_raw = record.get(SBDB_FIELD_SPKID)
    if spkid_raw is None or spkid_raw == "":
        raise ValueError("missing value for spkid")

    return TnoRecord(
        spkid=spkid_raw,
        full_name=full_name,
        designation=_optional_designation(record.get(SBDB_FIELD_DESIGNATION)),
        semimajor_axis_au=a,
        eccentricity=e,
        inclination_deg=_coerce_float(record.get(SBDB_FIELD_INCLINATION), "i"),
        ascending_node_deg=_coerce_float(record.get(SBDB_FIELD_ASCENDING_NODE), "om"),
        argument_of_perihelion_deg=_coerce_float(record.get(SBDB_FIELD_ARGUMENT_PERIHELION), "w"),
        perihelion_au=q,
        epoch_jd=_coerce_float(record.get(SBDB_FIELD_EPOCH), "epoch"),
        sbdb_perihelion_au=q_sbdb,
    )


def _optional_designation(value: Any) -> str | None:
    if value is None or value == "":
        return None
    return str(value).strip()


def from_sbdb_row(fields: Sequence[str], values: Sequence[Any]) -> TnoRecord:
    """Build a record from an SBDB Query API `fields` / `data` row pair."""
    return from_sbdb_mapping(_row_to_mapping(fields, values))