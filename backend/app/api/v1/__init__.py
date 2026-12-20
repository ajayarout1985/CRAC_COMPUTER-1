"""CRAC COMPUTER — API v1 Routes Package Initialization"""

from fastapi import APIRouter

# Create the v1 router. For Phase 1 we keep it empty; sub-modules will be added in later phases.
router = APIRouter(prefix="/v1", tags=["v1"])

# NOTE: Sub‑module routers (auth, public, etc.) are not imported yet.
# They will be added as the project progresses.
