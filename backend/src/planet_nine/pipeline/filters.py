"""
Literature-aligned catalogue cuts for comparing against published studies.

Cuts are explicit parameters with citation text — not silent retuning of paper samples.
See docs/sources.md and docs/data-provenance.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from planet_nine.models import TnoRecord

# Provenance strings are surfaced in API/UI in later phases.
BATYGIN_BROWN_2016_PROVENANCE = (
    "Batygin & Brown (2016), Astronomical Journal; distant-object cuts "
    "q > 30 au and a > 150 au as documented in docs/data-provenance.md."
)
TRUJILLO_SHEPPARD_2014_PROVENANCE = (
    "Trujillo & Sheppard (2014), Nature; distant KBO context with "
    "q > 30 au and a > 50 au for wide semimajor-axis comparisons (not the full paper sample)."
)
BATYGIN_HIGH_A_PROVENANCE = (
    "Extension using a > 250 au with q > 30 au, aligned with distant-ETNO discussions "
    "in Batygin & Brown (2016) and follow-on work; see docs/sources.md."
)


@dataclass(frozen=True)
class CataloguePreset:
    name: str
    title: str
    provenance: str
    min_perihelion_au: float | None = None
    min_semimajor_axis_au: float | None = None
    max_semimajor_axis_au: float | None = None

    def describe(self) -> str:
        parts = [self.title, self.provenance]
        cuts: list[str] = []
        if self.min_perihelion_au is not None:
            cuts.append(f"q > {self.min_perihelion_au:g} au")
        if self.min_semimajor_axis_au is not None:
            cuts.append(f"a > {self.min_semimajor_axis_au:g} au")
        if self.max_semimajor_axis_au is not None:
            cuts.append(f"a < {self.max_semimajor_axis_au:g} au")
        if cuts:
            parts.append("Cuts: " + ", ".join(cuts))
        return " — ".join(parts[:2]) + (f" ({parts[2]})" if len(parts) > 2 else "")


PRESET_BATYGIN2016_STYLE = CataloguePreset(
    name="batygin2016_style",
    title="Batygin & Brown (2016) distant ETNO-style cut",
    provenance=BATYGIN_BROWN_2016_PROVENANCE,
    min_perihelion_au=30.0,
    min_semimajor_axis_au=150.0,
)

PRESET_TRUJILLO2014_DISTANT = CataloguePreset(
    name="trujillo2014_distant",
    title="Trujillo & Sheppard (2014) distant KBO context",
    provenance=TRUJILLO_SHEPPARD_2014_PROVENANCE,
    min_perihelion_au=30.0,
    min_semimajor_axis_au=50.0,
)

PRESET_BATYGIN_HIGH_SEMIMAJOR = CataloguePreset(
    name="batygin2016_high_a",
    title="Very distant ETNO extension (a > 250 au)",
    provenance=BATYGIN_HIGH_A_PROVENANCE,
    min_perihelion_au=30.0,
    min_semimajor_axis_au=250.0,
)

PRESETS_BY_NAME: dict[str, CataloguePreset] = {
    p.name: p
    for p in (
        PRESET_BATYGIN2016_STYLE,
        PRESET_TRUJILLO2014_DISTANT,
        PRESET_BATYGIN_HIGH_SEMIMAJOR,
    )
}


def list_presets() -> list[CataloguePreset]:
    return list(PRESETS_BY_NAME.values())


def get_preset(name: str) -> CataloguePreset:
    try:
        return PRESETS_BY_NAME[name]
    except KeyError as exc:
        available = ", ".join(sorted(PRESETS_BY_NAME))
        raise KeyError(f"unknown preset {name!r}; available: {available}") from exc


def record_matches_preset(record: TnoRecord, preset: CataloguePreset) -> bool:
    if preset.min_perihelion_au is not None and record.perihelion_au <= preset.min_perihelion_au:
        return False
    if preset.min_semimajor_axis_au is not None and record.semimajor_axis_au <= preset.min_semimajor_axis_au:
        return False
    if preset.max_semimajor_axis_au is not None and record.semimajor_axis_au >= preset.max_semimajor_axis_au:
        return False
    return True


def apply_preset(records: list[TnoRecord], preset: CataloguePreset | str) -> list[TnoRecord]:
    resolved = get_preset(preset) if isinstance(preset, str) else preset
    return [record for record in records if record_matches_preset(record, resolved)]