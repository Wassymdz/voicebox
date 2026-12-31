"""Strict RS256 identity assertion validation.

The selected access gateway must issue a signed JWT whose issuer, audience and
public key are configured out-of-band on the bridge host. This module does not
fetch keys, follow URLs, or trust identity headers supplied by the browser.
"""
from dataclasses import dataclass
import jwt
from jwt import InvalidTokenError
from .settings import Settings


@dataclass(frozen=True)
class VerifiedIdentity:
    subject: str
    issuer: str
    audience: str


class IdentityVerificationError(Exception):
    """Raised when an external identity assertion cannot be trusted."""


def verify_identity_token(token: str, settings: Settings) -> VerifiedIdentity:
    if not token or len(token) > 16_384:
        raise IdentityVerificationError("Missing or oversized identity assertion")
    if not all((settings.bridge_identity_issuer,
                settings.bridge_identity_audience,
                settings.bridge_identity_public_key_pem,
                settings.bridge_allowed_subjects)):
        raise IdentityVerificationError("Identity verification is not configured")
    try:
        claims = jwt.decode(
            token,
            settings.bridge_identity_public_key_pem,
            algorithms=["RS256"],
            issuer=settings.bridge_identity_issuer,
            audience=settings.bridge_identity_audience,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except InvalidTokenError as exc:
        raise IdentityVerificationError("Invalid identity assertion") from exc
    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject.strip() or len(subject) > 255:
        raise IdentityVerificationError("Invalid identity subject")
    allowed_subjects = {item.strip() for item in settings.bridge_allowed_subjects.split(",") if item.strip()}
    if not allowed_subjects or subject not in allowed_subjects:
        raise IdentityVerificationError("Identity subject is not authorized")
    return VerifiedIdentity(
        subject=subject,
        issuer=settings.bridge_identity_issuer,
        audience=settings.bridge_identity_audience,
    )
