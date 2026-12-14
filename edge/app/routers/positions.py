from fastapi import APIRouter

from ..models import PositionSample
from ..services.vehicles import ingest

router = APIRouter()


@router.post("/telemetry")
async def telemetry(s: PositionSample):
    return ingest("telemetry", s)


@router.post("/safety/position")
async def safety_position(s: PositionSample):
    return ingest("safety", s)
