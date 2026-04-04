from pydantic import BaseModel

class Action(BaseModel):
    command: str
    server_id: str


class Observation(BaseModel):
    servers: list