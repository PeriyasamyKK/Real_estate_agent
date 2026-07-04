from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class ChatRequest(BaseModel):
    session_id: str
    message: str


class PropertyCard(BaseModel):
    id: str
    title: str
    price: int
    bhk: str
    sqft: int
    locality: str
    city: str
    pros: List[str] = []
    cons: List[str] = []


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    properties: List[PropertyCard] = []
    session_state: Dict[str, Any] = {}


class SessionState(BaseModel):
    session_id: str
    budget: Optional[int] = None
    preferred_localities: List[str] = []
    commute: Optional[Dict[str, Any]] = None
    family_size: Optional[int] = None
    must_have_amenities: List[str] = []
    liked_homes: List[str] = []
    rejected_homes: List[str] = []
