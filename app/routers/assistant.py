from fastapi import APIRouter
from app.schemas import AssistantRequest
from app.llm.assistant import chat

router = APIRouter(tags=["assistant"])

@router.post("/assistant")
def assistant(req: AssistantRequest):
    return {"reply": chat(req.query, req.history)}
