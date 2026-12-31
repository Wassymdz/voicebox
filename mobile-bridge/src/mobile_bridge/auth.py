"""FastAPI dependency for cryptographically verified bridge identities."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .identity import IdentityVerificationError, VerifiedIdentity, verify_identity_token
from .settings import Settings

_bearer = HTTPBearer(auto_error=False)


def identity_dependency(settings: Settings):
    async def dependency(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    ) -> VerifiedIdentity:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
                headers={"WWW-Authenticate": "Bearer"},
            )
        try:
            return verify_identity_token(credentials.credentials, settings)
        except IdentityVerificationError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or unauthorized identity assertion",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
    return dependency
