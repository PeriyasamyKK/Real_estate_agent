from typing import Optional, List
from pydantic import BaseModel, Field
from langchain_core.tools import StructuredTool

from app.agent.memory import session_memory


class UpdatePreferencesInput(BaseModel):
    budget: Optional[int] = Field(None, description="Max budget in USD")
    preferred_localities: Optional[List[str]] = Field(
        None, description="Preferred localities/neighborhoods/cities to add"
    )
    commute_mode: Optional[str] = Field(None, description="Preferred commute mode: walk, bike, drive, transit")
    commute_max_minutes: Optional[int] = Field(None, description="Max acceptable commute time in minutes")
    commute_destination: Optional[str] = Field(None, description="Commute destination, e.g. workplace address")
    family_size: Optional[int] = Field(None, description="Number of people in the household")
    must_have_amenities: Optional[List[str]] = Field(
        None, description="Amenities the user requires, e.g. schools, parks, gym"
    )
    liked_home_ids: Optional[List[str]] = Field(None, description="Listing IDs the user liked")
    rejected_home_ids: Optional[List[str]] = Field(None, description="Listing IDs the user rejected")


def make_update_preferences_tool(session_id: str) -> StructuredTool:
    """Build a session-scoped tool that writes preferences into session memory."""

    def _update(
        budget: Optional[int] = None,
        preferred_localities: Optional[List[str]] = None,
        commute_mode: Optional[str] = None,
        commute_max_minutes: Optional[int] = None,
        commute_destination: Optional[str] = None,
        family_size: Optional[int] = None,
        must_have_amenities: Optional[List[str]] = None,
        liked_home_ids: Optional[List[str]] = None,
        rejected_home_ids: Optional[List[str]] = None,
    ) -> dict:
        commute = None
        if commute_mode or commute_max_minutes or commute_destination:
            commute = {
                "mode": commute_mode,
                "max_minutes": commute_max_minutes,
                "destination": commute_destination,
            }
        state = session_memory.update(
            session_id,
            budget=budget,
            preferred_localities=preferred_localities,
            commute=commute,
            family_size=family_size,
            must_have_amenities=must_have_amenities,
            liked_homes=liked_home_ids,
            rejected_homes=rejected_home_ids,
        )
        return {"status": "updated", "session_state": state}

    return StructuredTool.from_function(
        func=_update,
        name="update_session_preferences",
        description=(
            "Persist or update the user's known preferences in session memory whenever they "
            "reveal budget, preferred localities, commute needs, family size, must-have "
            "amenities, or like/reject a specific listing. Call this proactively as soon as "
            "new preference info appears in the conversation."
        ),
        args_schema=UpdatePreferencesInput,
    )
