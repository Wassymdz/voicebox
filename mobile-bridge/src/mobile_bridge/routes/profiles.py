"""Authenticated, read-only voice profile endpoint."""
from fastapi import APIRouter, Depends, HTTPException

from ..auth import identity_dependency
from ..identity import VerifiedIdentity
from ..settings import Settings
from ..voicebox_client import VoiceboxClient, VoiceboxUpstreamError

router = APIRouter(prefix="/api", tags=["mobile-bridge"])


def build_profiles_router(settings: Settings) -> APIRouter:
    secured = APIRouter(prefix="/api", tags=["mobile-bridge"])
    identity = identity_dependency(settings)

    @secured.get("/profiles")
    async def list_profiles(user: VerifiedIdentity = Depends(identity)):
        # Single-user allowlist deployment only. No multi-user profile isolation
        # is implied; production allowlist must contain the sole authorized subject.
        client = VoiceboxClient(settings)
        try:
            profiles = await client.list_profiles()
        except VoiceboxUpstreamError as exc:
            raise HTTPException(status_code=502, detail="Voicebox profile service unavailable") from exc

        safe_profiles = []
        for profile in profiles:
            profile_id = profile.get("id")
            name = profile.get("name")
            language = profile.get("language")
            if not all(isinstance(value, str) and value for value in (profile_id, name, language)):
                continue
            if language not in {"fr", "ar", "en"}:
                continue
            safe_profiles.append({
                "id": profile_id,
                "name": name,
                "language": language,
                "voice_type": profile.get("voice_type") if isinstance(profile.get("voice_type"), str) else None,
            })
        return {"items": safe_profiles}

    return secured
