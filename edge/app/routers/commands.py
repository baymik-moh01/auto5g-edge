from fastapi import APIRouter, HTTPException

from ..models import AckRequest
from ..services.commands import apply_ack, dispatch
from ..services.store import KNOWN_VEHICLES

router = APIRouter()


@router.get("/vehicles/{vehicle_id}/commands")
async def get_commands(vehicle_id: str):
    if vehicle_id not in KNOWN_VEHICLES:
        raise HTTPException(404, "unknown vehicle")
    return {"commands": dispatch(vehicle_id)}


@router.post("/commands/{command_id}/ack")
async def ack(command_id: str, a: AckRequest):
    apply_ack(command_id, a)
    return {"accepted": True}
