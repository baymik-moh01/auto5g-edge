from fastapi import APIRouter

from ..services.commands import expire_commands
from ..services.store import events
from ..services.vehicles import snapshot

router = APIRouter()


@router.get("/vehicles")
async def vehicles():
    return {"vehicles": snapshot()}


@router.get("/events")
async def get_events():
    expire_commands()
    return {"events": events[-100:]}
