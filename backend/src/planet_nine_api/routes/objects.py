from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from planet_nine import FRAME_J2000_ECLIPTIC
from planet_nine.pipeline.filters import get_preset, list_presets
from planet_nine.pipeline.manifest import read_manifest
from planet_nine.pipeline.paths import default_manifest_path
from planet_nine_api.deps import get_catalogue_store

router = APIRouter(prefix="/objects", tags=["objects"])


def _snapshot_context() -> dict[str, Any] | None:
    try:
        return read_manifest(default_manifest_path())
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return None


@router.get("")
def list_objects(
    min_a: float | None = Query(default=None, description="Minimum semimajor axis (au), strict >"),
    min_q: float | None = Query(default=None, description="Minimum perihelion distance (au), strict >"),
    preset: str | None = Query(
        default=None,
        description="Named literature-aligned catalogue preset",
    ),
    limit: int = Query(default=100, ge=1, le=10_000),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    preset_meta = None
    if preset is not None:
        try:
            resolved = get_preset(preset)
        except KeyError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        preset_meta = {
            "name": resolved.name,
            "title": resolved.title,
            "provenance": resolved.provenance,
        }

    store = get_catalogue_store()
    records = store.list_records(
        min_a=min_a,
        min_q=min_q,
        preset=preset,
        limit=limit,
        offset=offset,
    )

    return {
        "reference_frame": FRAME_J2000_ECLIPTIC,
        "snapshot": _snapshot_context(),
        "preset": preset_meta,
        "count": len(records),
        "limit": limit,
        "offset": offset,
        "objects": [record.to_api_dict() for record in records],
    }


@router.get("/presets")
def catalogue_presets() -> dict[str, Any]:
    return {
        "presets": [
            {
                "name": p.name,
                "title": p.title,
                "provenance": p.provenance,
                "description": p.describe(),
            }
            for p in list_presets()
        ]
    }


@router.get("/{spkid}")
def get_object(spkid: str) -> dict[str, Any]:
    store = get_catalogue_store()
    record = store.get_by_spkid(spkid)
    if record is None:
        raise HTTPException(status_code=404, detail=f"No catalogue entry for spkid {spkid!r}")

    payload = record.to_api_dict()
    payload["snapshot"] = _snapshot_context()
    return payload