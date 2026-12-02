# Data provenance

All observational evidence in the Planet Nine Evidence Analyser is intended to trace to **NASA/JPL Small-Body Database (SBDB)** records or other publicly documented SSD services. Generated snapshots are versioned so analyses can be reproduced.

## Reference frame and elements

| Quantity | SBDB field | Notes |
| --- | --- | --- |
| Semimajor axis | `a` | au |
| Eccentricity | `e` | dimensionless |
| Inclination | `i` | degrees, J2000 ecliptic |
| Longitude of ascending node | `om` | degrees |
| Argument of perihelion | `w` | degrees |
| Perihelion distance | `q` | au; related to `a` and `e` in code via `planet_nine.conventions` |
| Epoch | `epoch` | epoch of osculating elements |

The canonical in-code frame label is `J2000 ecliptic` (see `backend/src/planet_nine/conventions.py`).

## Longitude of perihelion

Published clustering studies often use longitude of perihelion

\[\varpi = \omega + \Omega\]

(in degrees, modulo 360°), with \(\omega\) = argument of perihelion (`w`) and \(\Omega\) = longitude of ascending node (`om`). Implementations must not mix mean or barycentric elements without an explicit transform.

## Snapshot manifest (Phase 1+)

Future pipeline runs will write `data/manifest.json` containing at minimum:

- ISO 8601 fetch timestamp (UTC)
- Exact SBDB query URL or API parameters
- Record count and content hash
- Tool versions (Python package, dependency pins)

Operational steps are in [`pipeline.md`](pipeline.md). Generated snapshots are local by default; you may commit `data/manifest.json` when pinning a reproducible catalogue state.

## Comparisons to the literature

When reproducing figures or cuts from papers (for example `q > 30\,\mathrm{au}` and `a > 150\,\mathrm{au}`), the UI and API will name the **paper, section, and object list rule** so results are comparable rather than silently re-tuned.