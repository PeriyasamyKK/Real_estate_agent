from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from app.config import settings
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.memory import session_memory
from app.tools.nominatim_tool import geocode_location
from app.tools.opentripmap_tool import find_nearby_places
from app.tools.listings_tool import search_listings
from app.tools.commute_tool import estimate_commute
from app.tools.session_tool import make_update_preferences_tool
from app.observability.langfuse_client import get_langfuse_handler

BASE_TOOLS = [geocode_location, find_nearby_places, search_listings, estimate_commute]

_llm = None


def get_llm() -> ChatOpenAI:
    """Gemini, called through its OpenAI-compatible endpoint so the rest of the
    LangChain stack (tool calling, streaming, etc.) works unmodified."""
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model=settings.gemini_model_name,
            api_key=settings.gemini_api_key,
            base_url=settings.gemini_base_url,
            temperature=0.3,
        )
    return _llm


def build_agent_executor(session_id: str) -> AgentExecutor:
    """Build a fresh agent executor per request, since the update_session_preferences
    tool is scoped (closed over) a specific session_id."""
    tools = BASE_TOOLS + [make_update_preferences_tool(session_id)]

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder("chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )
    agent = create_tool_calling_agent(get_llm(), tools, prompt)
    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        max_iterations=8,
        handle_parsing_errors=True,
        return_intermediate_steps=True,
    )


def _history_to_messages(history: List[Dict[str, str]]):
    msgs = []
    for turn in history:
        if turn["role"] == "user":
            msgs.append(HumanMessage(content=turn["content"]))
        else:
            msgs.append(AIMessage(content=turn["content"]))
    return msgs


def run_agent_turn(session_id: str, message: str) -> Dict[str, Any]:
    state = session_memory.get(session_id)
    chat_history = _history_to_messages(state.get("conversation_history", []))

    session_context = (
        "\n\n[Current session memory — use this, don't ask for info the user already gave]\n"
        f"Budget: {state.get('budget')}\n"
        f"Preferred localities: {state.get('preferred_localities')}\n"
        f"Commute preference: {state.get('commute')}\n"
        f"Family size: {state.get('family_size')}\n"
        f"Must-have amenities: {state.get('must_have_amenities')}\n"
        f"Liked homes: {state.get('liked_homes')}\n"
        f"Rejected homes: {state.get('rejected_homes')}\n"
    )

    handler = get_langfuse_handler(session_id)
    callbacks = [handler] if handler else []

    executor = build_agent_executor(session_id)
    result = executor.invoke(
        {"input": message + session_context, "chat_history": chat_history},
        config={"callbacks": callbacks, "metadata": {"session_id": session_id}},
    )

    reply = result.get("output", "")

    # Pull structured listing data out of any search_listings tool call so the
    # frontend can render property cards instead of parsing free text.
    properties = []
    for action, observation in result.get("intermediate_steps", []):
        tool_name = getattr(action, "tool", "")
        if tool_name == "search_listings" and isinstance(observation, dict):
            properties = observation.get("listings", [])

    session_memory.append_history(session_id, "user", message)
    session_memory.append_history(session_id, "assistant", reply)

    return {
        "reply": reply,
        "properties": properties,
        "session_state": session_memory.get(session_id),
    }
