from fastapi import APIRouter, Depends

from app.agent.memory import session_memory
from app.auth.jwt_validator import get_current_user

router = APIRouter()


@router.get("/session/{session_id}")
def get_session(session_id: str, user: dict = Depends(get_current_user)):
    return session_memory.get(session_id)


@router.delete("/session/{session_id}")
def delete_session(session_id: str, user: dict = Depends(get_current_user)):
    session_memory.reset(session_id)
    return {"status": "reset", "session_id": session_id}
