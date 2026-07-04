from app.config import settings

_langfuse_client = None


def get_langfuse_client():
    """Lazily construct a Langfuse client, or return None if not configured."""
    global _langfuse_client
    if not settings.langfuse_secret_key or not settings.langfuse_public_key:
        return None
    if _langfuse_client is None:
        try:
            from langfuse import Langfuse

            _langfuse_client = Langfuse(
                secret_key=settings.langfuse_secret_key,
                public_key=settings.langfuse_public_key,
                host=settings.langfuse_host,
            )
        except Exception as e:  # pragma: no cover
            print(f"[langfuse] client init failed: {e}")
            return None
    return _langfuse_client


def get_langfuse_handler(session_id: str):
    """Return a fresh LangChain CallbackHandler tagged with the session id, or None."""
    if not settings.langfuse_secret_key or not settings.langfuse_public_key:
        return None
    try:
        from langfuse.callback import CallbackHandler

        return CallbackHandler(
            secret_key=settings.langfuse_secret_key,
            public_key=settings.langfuse_public_key,
            host=settings.langfuse_host,
            session_id=session_id,
        )
    except Exception as e:  # pragma: no cover
        print(f"[langfuse] handler init failed: {e}")
        return None
