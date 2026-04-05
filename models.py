from pydantic import BaseModel
from typing import List, Optional


class Action(BaseModel):
    """OpenEnv-compliant action for CloudEnv."""
    command: str       # e.g. "RESTART"
    server_id: str     # e.g. "server-2"


class ServerObservation(BaseModel):
    id: str
    status: str          # "RUNNING" | "ERROR"
    cpu: int
    latency: int
    dependencies: List[str]


class Observation(BaseModel):
    servers: List[ServerObservation]


class StepResult(BaseModel):
    observation: Observation
    reward: float
    done: bool
    info: dict