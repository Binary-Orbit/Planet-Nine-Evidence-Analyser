from __future__ import annotations

import uvicorn
from fastapi import FastAPI

from planet_nine import FRAME_J2000_ECLIPTIC
from planet_nine_api.routes.objects import router as objects_router

app = FastAPI(
    title="Planet Nine Evidence Analyser",
    description=(
        "API for real TNO data, simulations, and hypothesis comparison. "
        "Endpoints expand as development phases land."
    ),
    version="0.1.0",
)

app.include_router(objects_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "reference_frame": FRAME_J2000_ECLIPTIC}


def main() -> None:
    uvicorn.run(
        "planet_nine_api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )


if __name__ == "__main__":
    main()