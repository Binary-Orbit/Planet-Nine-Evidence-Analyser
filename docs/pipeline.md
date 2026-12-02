# Data pipeline

This document describes how to refresh the local TNO catalogue from NASA/JPL SBDB and serve it via the API. For field definitions and provenance policy, see [`data-provenance.md`](data-provenance.md).

## Prerequisites

- Python 3.11+
- Install the backend package from [`backend/`](../backend): `pip install -e ".[dev]"` (run from the `backend` directory)
- Run commands from the **repository root** so default paths resolve to [`data/`](../data/)

## Refresh the catalogue

The refresh command:

1. Queries JPL [SBDB Query API](https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html) for trans-Neptunian **asteroids** (`sb-class=TNO`) with **q > 30 au**
2. Normalises and validates records
3. Writes SQLite to `data/snapshots/catalogue.db`
4. Stores raw JSON under `data/snapshots/raw/` (gitignored)
5. Writes `data/manifest.json` (fetch time, query URL, record counts, content hash)

```powershell
cd backend
pip install -e ".[dev]"

cd ..
planet-nine-refresh -v
```

Equivalent module invocation:

```powershell
python -m planet_nine.pipeline refresh -v
```

### Offline / test refresh (fixture)

```powershell
planet-nine-refresh --fixture backend/tests/fixtures/sbdb_query_sample.json --data-root data
```

### Environment overrides

| Variable | Purpose |
| --- | --- |
| `PLANET_NINE_DATA_ROOT` | Root directory for `snapshots/` and `manifest.json` (default: `./data` resolved from cwd) |
| `PLANET_NINE_CATALOGUE_DB` | SQLite path used by the API (default: `<data-root>/snapshots/catalogue.db`) |

## Run the API

After a refresh:

```powershell
$env:PLANET_NINE_DATA_ROOT = (Resolve-Path data)
planet-nine-api
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for interactive OpenAPI documentation.

### Example requests

- `GET /health`
- `GET /objects?min_a=150`
- `GET /objects?preset=batygin2016_style`
- `GET /objects/90377`
- `GET /objects/presets`

## What is committed to git

| Path | Committed? |
| --- | --- |
| `data/snapshots/catalogue.db` | No (local snapshot) |
| `data/snapshots/raw/*.json` | No |
| `data/manifest.json` | Yes, when you choose to commit a known snapshot state |
| `backend/tests/fixtures/` | Yes (test payloads only) |