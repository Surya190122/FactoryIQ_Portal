"""
Nexgile-FactoryIQ Manufacturing Excellence Portal -- backend entrypoint.

Wires together every functional module from the spec as an independent,
self-contained FastAPI router:

  A. Program/Project Tracking      -> app.routers.program_tracking
  B. Production Visibility         -> app.routers.production_visibility
  C. Quality Management/Compliance -> app.routers.quality
  D. Supply Chain & Materials      -> app.routers.supply_chain
  E. After-Sales Service           -> app.routers.after_sales
  F. Collaboration/Docs/Knowledge  -> app.routers.collaboration
  4. Analytics & Reporting         -> app.routers.analytics (cross-module)

Run with:  uvicorn app.main:app --reload
Docs at:   http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app import models  # noqa: F401  -- ensures all model modules are registered
from app.routers import (
    program_tracking,
    production_visibility,
    quality,
    supply_chain,
    after_sales,
    collaboration,
    analytics,
    auth,
)

app = FastAPI(
    title="Nexgile-FactoryIQ Manufacturing Excellence Portal",
    description=(
        "Single portal for end-to-end visibility and collaboration across "
        "R&D, NPI, production, quality/compliance, program/project ops, "
        "logistics/supply chain, and after-sales/service. "
        "Auth demo: pass an `X-User` header (see /docs for valid demo users, "
        "e.g. `admin`, `pm.alice`, `eng.bob`, `qa.carol`, `sc.dave`, `svc.erin`, "
        "`cust.acme`, `cust.globex`)."
    ),
    version="1.0.0",
)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "portal": "Nexgile-FactoryIQ", "ui": "/portal/", "docs": "/docs"}



# Browser portal UI (served by the same FastAPI process so no Node.js/CORS setup is required).
app.mount("/portal", StaticFiles(directory="frontend", html=True), name="portal")

app.include_router(program_tracking.router)
app.include_router(production_visibility.router)
app.include_router(quality.router)
app.include_router(supply_chain.router)
app.include_router(after_sales.router)
app.include_router(collaboration.router)
app.include_router(analytics.router)
app.include_router(auth.router)
