"""Request models. Validation failures become FastAPI's default 422."""
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class PositionSample(BaseModel):
    vehicle_id: str
    sequence: int = Field(ge=0)
    timestamp: datetime
    x: float = Field(ge=0, le=200, allow_inf_nan=False)
    y: float = Field(ge=0, le=200, allow_inf_nan=False)
    speed_mps: float = Field(ge=0, allow_inf_nan=False)
    direction: Literal["NORTH", "SOUTH", "EAST", "WEST"]
    battery: float = Field(ge=0, le=100, allow_inf_nan=False)
    status: Literal["MOVING", "SLOWING", "STOPPED"]


class AckRequest(BaseModel):
    vehicle_id: str
    status: Literal["RECEIVED", "COMPLETED", "FAILED"]
    speed_mps: float = Field(ge=0, allow_inf_nan=False)
    timestamp: datetime
    reason: Optional[str] = None
