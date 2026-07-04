# 🏠 Real Estate Assistant & Home Recommendation Agent

A conversational AI agent that helps users find homes based on budget, location, commute needs,
and lifestyle — built with **FastAPI + LangChain (Gemini)**, **Nominatim** geocoding,
**OpenTripMap** points-of-interest, **Langfuse** observability, **Auth0** authentication, and a
**Streamlit** chat frontend.

This is a fully runnable scaffold: real API integrations, a working agent with tools, session
memory, JWT-protected endpoints, and tracing — using a small bundled mock listings dataset so you
can run it end-to-end without a real MLS feed.

---

## 1. Architecture

```
Streamlit (Auth0 login + chat UI)
        │  Bearer JWT
        ▼
FastAPI backend  ──►  JWT validation (Auth0 JWKS)
        │
        ▼
LangChain Agent (Gemini, tool-calling)
        │
   ┌────┼─────────────┬───────────────┬─────────────────────┐
   ▼    ▼              ▼               ▼                     ▼
Nominatim  OpenTripMap  search_listings  estimate_commute  update_session_preferences
(geocode)  (POIs)       (mock listings)  (haversine ETA)    (session memory)
        │
        ▼
   Langfuse trace (LLM calls, tool calls, latency)
```

See `docs/README.md`-equivalent detail in the original design doc for sequence diagrams of the
three core workflows (budget→homes, property→insights, lifestyle→areas) — the agent implements
all three by letting the LLM choose tools dynamically; there's no hardcoded branching.

## 2. Project structure

```
real-estate-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app entrypoint
│   │   ├── config.py                # env var loading
│   │   ├── api/                     # routes: /chat, /session, /health
│   │   ├── auth/                    # Auth0 JWT validation
│   │   ├── agent/                   # agent factory, prompts, session memory
│   │   ├── tools/                   # Nominatim, OpenTripMap, listings, commute, session tools
│   │   ├── observability/           # Langfuse client + callback handler
│   │   └── schemas/                 # Pydantic models
│   ├── data/mock_listings.json      # bundled mock property dataset
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── streamlit_app.py             # chat UI + Auth0 login flow
│   ├── requirements.txt
│   └── .env.example
└── README.md
```

## 3. Prerequisites

- Python 3.10+
- A **Gemini API key** — https://aistudio.google.com/apikey
- An **Auth0** tenant (free tier works) — https://auth0.com
- A **Langfuse** account (cloud or self-hosted) — https://cloud.langfuse.com
- Optionally an **OpenTripMap** API key — https://opentripmap.io/product (POI lookups are skipped
  gracefully with a clear message if this is omitted)

## 4. Auth0 setup

1. Create a **Regular Web Application** in Auth0.
   - Allowed Callback URLs: `http://localhost:8501`
   - Allowed Logout URLs: `http://localhost:8501`
   - Allowed Web Origins: `http://localhost:8501`
2. Create an **API** in Auth0 (Applications → APIs → Create API).
   - Identifier (this becomes `AUTH0_AUDIENCE`), e.g. `https://real-estate-assistant-api`
   - Signing algorithm: RS256
3. Copy `AUTH0_DOMAIN`, `AUTH0_CLIENT_ID`, `AUTH0_CLIENT_SECRET` from the application settings, and
   `AUTH0_AUDIENCE` from the API identifier, into **both** `backend/.env` and `frontend/.env`.

> To skip Auth0 while developing locally, set `AUTH_ENABLED=false` in **both** `.env` files — the
> backend will stop requiring a bearer token and the Streamlit app will skip the login screen.

## 5. Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # fill in GEMINI_API_KEY, AUTH0_*, LANGFUSE_*, OPENTRIPMAP_API_KEY
uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` for interactive API docs, and `http://localhost:8000/health` to
confirm it's running.

## 6. Frontend setup

In a second terminal:

```bash
cd frontend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # same AUTH0_* values as backend, plus BACKEND_URL
streamlit run streamlit_app.py
```

Open `http://localhost:8501`, log in via Auth0, and start chatting, e.g.:

> "I have a budget of $400k, want a family home near good schools in Austin"

## 7. Testing the backend directly (no frontend)

With `AUTH_ENABLED=false` in `backend/.env`:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "demo-1", "message": "I have a budget of $400k for a family home near good schools in Austin"}'

curl http://localhost:8000/session/demo-1
```

## 8. Observability (Langfuse)

Every `/chat` call is traced end-to-end: the top-level agent run, each individual tool call
(`geocode_location`, `find_nearby_places`, `search_listings`, `estimate_commute`,
`update_session_preferences`), token usage, latency, and errors. Traces are tagged with
`session_id` so you can filter a user's whole conversation in the Langfuse dashboard.

## 9. Session memory

Held in-memory per `session_id` (see `backend/app/agent/memory.py`): budget, preferred localities,
commute preference, family size, must-have amenities, liked/rejected listing IDs, and a trimmed
conversation history. The agent has a dedicated `update_session_preferences` tool it calls whenever
it learns something new, so memory updates are driven by the LLM's own reasoning rather than
regex/keyword matching.

## 10. Notes & swap-in points

- **Listings**: `backend/data/mock_listings.json` + `tools/listings_tool.py` — swap for a real
  MLS/Zillow-style API by changing `search_listings`'s implementation; the tool signature/contract
  can stay the same.
- **Commute**: `tools/commute_tool.py` uses straight-line (haversine) distance as an approximation.
  Swap in a routing API (OSRM, Google Directions) for real ETAs.
- **Session store**: in-memory, per-process. Swap `agent/memory.py` for a Redis-backed store for
  multi-instance deployments or persistence across restarts.
- **OpenTripMap kinds**: the `education`/`healthcare`/`transport`/`leisure`/`sport`/`shops`
  taxonomy is OpenTripMap's own category system — see their docs for the full list if you want to
  fine-tune which POIs get surfaced.

## 11. Roadmap / stretch goals

- Redis-backed session memory for multi-instance deployments
- Real listings API integration
- Map rendering (Leaflet/Mapbox) using Nominatim coordinates
- Side-by-side property comparison view
- Response caching for Nominatim/OpenTripMap to respect rate limits
