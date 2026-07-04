from fastapi import APIRouter, Depends, HTTPException

from app.schemas.models import ChatRequest, ChatResponse, PropertyCard
from app.agent.agent_factory import run_agent_turn
from app.auth.jwt_validator import get_current_user

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, user: dict = Depends(get_current_user)):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message cannot be empty")

    try:
        result = run_agent_turn(req.session_id, req.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {e}")

    properties = []
    for p in result.get("properties", []):
        try:
            properties.append(
                PropertyCard(
                    id=str(p.get("id", "")),
                    title=p.get("title", "Property"),
                    price=int(p.get("price", 0)),
                    bhk=str(p.get("bhk", "-")),
                    sqft=int(p.get("sqft", 0)),
                    locality=p.get("locality", ""),
                    city=p.get("city", ""),
                    pros=p.get("pros", []),
                    cons=p.get("cons", []),
                )
            )
        except Exception:
            continue

    return ChatResponse(
        session_id=req.session_id,
        reply=result["reply"],
        properties=properties,
        session_state=result["session_state"],
    )
