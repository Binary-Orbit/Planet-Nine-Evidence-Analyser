# Planet Nine Evidence Analyser

An interactive computational observatory for the distant outer Solar System. The project brings together **real trans-Neptunian object (TNO) orbital data**, **numerical experiments**, and **published research** so you can see what is observed, what has been proposed to explain it, and how well each explanation holds up—without pretending the answer is settled.

## The question

Beyond Neptune lies a sparse population of icy worlds on long, eccentric orbits. Some of these bodies share striking alignments in how their orbits are oriented in space. Since the mid-2010s, researchers have argued about whether that structure is a genuine dynamical signal, an artefact of how surveys find faint objects, or both. One influential idea is a distant, unseen planet—popularly called **Planet Nine**—but it is a *hypothesis*, not a confirmed world.

This software is built to **investigate that debate with computation**: visualise real catalogues, run controlled simulations, and compare models against measurements—always with citations and uncertainty on display.

## What you will find here

| Layer | Role |
| --- | --- |
| **Data** | Orbital elements and metadata from NASA/JPL's Small-Body Database, versioned and traceable |
| **Dynamics** | N-body and orbital-mechanics tooling (REBOUND-based) for hypothetical perturbers and time evolution |
| **Analysis** | Statistics that echo published clustering studies, plus survey-bias context from the literature |
| **Interface** | A web experience with guided tours for newcomers and detailed panels for technical readers |

The application is being developed in phases. Early commits establish structure and scientific conventions; later releases add the data pipeline, interactive visualisation, and experiment laboratory described in the project documentation.

## Principles

- **Real data only** for observational evidence—no fabricated catalogues standing in for the sky.
- **Academic sources** behind scientific claims; disagreements in the literature are presented, not flattened.
- **No forced verdict**—the tool reports fit, failure modes, and limitations; it does not declare Planet Nine real or ruled out.

## Repository layout

```
backend/     Scientific code, API, and dynamics
frontend/    Interactive web interface
docs/        Provenance, references, and technical notes
data/        Local snapshot storage (generated data is not committed by default)
```

Further detail on data sources and orbital conventions is in [`docs/`](docs/).

## Licence

MIT — see [LICENSE](LICENSE).

## Acknowledgements

Orbital data are provided via the [JPL Small-Body Database](https://ssd.jpl.nasa.gov/sbdb.html) and related SSD services. Methodology and interpretation follow peer-reviewed work cited in [`docs/sources.md`](docs/sources.md).