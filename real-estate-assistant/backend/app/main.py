from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api import routes_chat, routes_session, routes_health

app = FastAPI(title="Real Estate Assistant API", version="1.0.0")

origins = (
    ["*"] if settings.cors_origins.strip() == "*" else [o.strip() for o in settings.cors_origins.split(",")]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_health.router, tags=["health"])
app.include_router(routes_chat.router, tags=["chat"])
app.include_router(routes_session.router, tags=["session"])


@app.get("/")
def root():
    return {"message": "Real Estate Assistant API is running. See /docs for interactive API docs."}
