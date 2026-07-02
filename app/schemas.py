from pydantic import BaseModel, Field

class PlanRequest(BaseModel):
    origin: str = Field(..., description="Stop id or name, e.g. 'Aluva' or 'M01'")
    destination: str = Field(..., description="Stop id or name")
    hour: int | None = Field(None, ge=0, le=23)
    day_of_week: int | None = Field(None, ge=0, le=6, description="0=Mon")

class AssistantRequest(BaseModel):
    query: str
    history: list[dict] | None = None
