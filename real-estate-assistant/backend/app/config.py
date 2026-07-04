import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    def __init__(self):
        # LLM (Gemini, called via its OpenAI-compatible endpoint)
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")
        self.gemini_model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-2.0-flash")
        self.gemini_base_url = os.getenv(
            "GEMINI_BASE_URL",
            "https://generativelanguage.googleapis.com/v1beta/openai/",
        )

        # Auth0
        self.auth0_domain = os.getenv("AUTH0_DOMAIN", "")
        self.auth0_client_id = os.getenv("AUTH0_CLIENT_ID", "")
        self.auth0_client_secret = os.getenv("AUTH0_CLIENT_SECRET", "")
        self.auth0_audience = os.getenv("AUTH0_AUDIENCE", "")
        self.auth_enabled = os.getenv("AUTH_ENABLED", "true").lower() == "true"

        # Langfuse
        self.langfuse_secret_key = os.getenv("LANGFUSE_SECRET_KEY", "")
        self.langfuse_public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "")
        self.langfuse_host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

        # External geo/POI APIs
        self.nominatim_base_url = os.getenv(
            "NOMINATIM_BASE_URL", "https://nominatim.openstreetmap.org"
        )
        self.opentripmap_api_key = os.getenv("OPENTRIPMAP_API_KEY", "")
        self.opentripmap_base_url = os.getenv(
            "OPENTRIPMAP_BASE_URL", "https://api.opentripmap.com/0.1/en/places"
        )

        # App
        self.cors_origins = os.getenv("CORS_ORIGINS", "*")


settings = Settings()
