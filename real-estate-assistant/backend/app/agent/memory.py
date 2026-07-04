import threading
from typing import Dict, Any


class SessionMemory:
    """Simple thread-safe in-memory session store.

    Swap this for a Redis-backed implementation if you need persistence
    across restarts or multi-instance deployments (see README roadmap).
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._sessions: Dict[str, Dict[str, Any]] = {}

    @staticmethod
    def _default_state(session_id: str) -> Dict[str, Any]:
        return {
            "session_id": session_id,
            "budget": None,
            "preferred_localities": [],
            "commute": None,
            "family_size": None,
            "must_have_amenities": [],
            "liked_homes": [],
            "rejected_homes": [],
            "conversation_history": [],
        }

    def get(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = self._default_state(session_id)
            return dict(self._sessions[session_id])

    def update(self, session_id: str, **kwargs) -> Dict[str, Any]:
        with self._lock:
            state = self._sessions.setdefault(session_id, self._default_state(session_id))
            for key, value in kwargs.items():
                if value is None:
                    continue
                if key in ("preferred_localities", "must_have_amenities", "liked_homes", "rejected_homes"):
                    existing = set(state.get(key, []))
                    incoming = value if isinstance(value, list) else [value]
                    existing.update([v for v in incoming if v])
                    state[key] = sorted(existing)
                else:
                    state[key] = value
            return dict(state)

    def append_history(self, session_id: str, role: str, content: str, max_turns: int = 12):
        with self._lock:
            state = self._sessions.setdefault(session_id, self._default_state(session_id))
            state["conversation_history"].append({"role": role, "content": content})
            state["conversation_history"] = state["conversation_history"][-max_turns:]

    def reset(self, session_id: str):
        with self._lock:
            self._sessions[session_id] = self._default_state(session_id)

    def delete(self, session_id: str):
        with self._lock:
            self._sessions.pop(session_id, None)


session_memory = SessionMemory()
