import requests
from jose import jwt
from jose.exceptions import ExpiredSignatureError, JWTClaimsError, JWTError
from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import settings

security = HTTPBearer(auto_error=False)

_jwks_cache = None


def _get_jwks() -> dict:
    global _jwks_cache
    if _jwks_cache is None:
        resp = requests.get(f"https://{settings.auth0_domain}/.well-known/jwks.json", timeout=10)
        resp.raise_for_status()
        _jwks_cache = resp.json()
    return _jwks_cache


def _get_rsa_key(token: str) -> dict:
    unverified_header = jwt.get_unverified_header(token)
    jwks = _get_jwks()
    for key in jwks.get("keys", []):
        if key["kid"] == unverified_header.get("kid"):
            return {"kty": key["kty"], "kid": key["kid"], "use": key["use"], "n": key["n"], "e": key["e"]}
    raise HTTPException(status_code=401, detail="Unable to find a matching JWKS key for this token")


def verify_token(token: str) -> dict:
    rsa_key = _get_rsa_key(token)
    try:
        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=["RS256"],
            audience=settings.auth0_audience,
            issuer=f"https://{settings.auth0_domain}/",
        )
        return payload
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except JWTClaimsError:
        raise HTTPException(status_code=401, detail="Invalid claims — check AUTH0_AUDIENCE/AUTH0_DOMAIN")
    except JWTError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {e}")


def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)) -> dict:
    """FastAPI dependency. If AUTH_ENABLED=false, auth is skipped entirely (useful for
    local development without an Auth0 tenant configured)."""
    if not settings.auth_enabled:
        return {"sub": "anonymous", "auth_disabled": True}
    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    return verify_token(credentials.credentials)
