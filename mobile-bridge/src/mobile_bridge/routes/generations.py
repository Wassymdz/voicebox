"""Authenticated generation submission and ownership-checked status."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from ..auth import identity_dependency
from ..identity import VerifiedIdentity
from ..schemas import GenerationCreate
from ..settings import Settings
from ..storage.ownership import OwnershipStore
from ..voicebox_client import VoiceboxClient, VoiceboxUpstreamError

TERMINAL = {"completed", "failed"}
router = APIRouter()


def build_generations_router(settings: Settings, store: OwnershipStore | None = None) -> APIRouter:
    secured = APIRouter(prefix="/api/generations", tags=["mobile-bridge"])
    identity = identity_dependency(settings)
    ownership = store or OwnershipStore(settings.bridge_db_path)

    @secured.post("", status_code=202)
    async def create_generation(
        request: GenerationCreate,
        user: VerifiedIdentity = Depends(identity),
    ):
        if not ownership.allow_generation_attempt(user.subject):
            raise HTTPException(status_code=429, detail="Generation rate limit reached")
        client = VoiceboxClient(settings)
        try:
            profiles = await client.list_profiles()
        except VoiceboxUpstreamError as exc:
            raise HTTPException(status_code=502, detail="Voicebox profile service unavailable") from exc

        profile = next((p for p in profiles if p.get("id") == request.profile_id), None)
        if profile is None:
            raise HTTPException(status_code=404, detail="Voice profile not found")
        if profile.get("language") != request.language:
            raise HTTPException(status_code=400, detail="Profile language does not match request")

        try:
            result = await client.create_generation(
                profile_id=request.profile_id,
                text=request.text,
                language=request.language,
                engine=request.engine,
                model_size=request.model_size,
            )
            ownership.add_generation(
                result["id"], user.subject, request.profile_id, request.language
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except VoiceboxUpstreamError as exc:
            raise HTTPException(status_code=502, detail="Voicebox generation service unavailable") from exc
        except Exception as exc:
            # Do not expose internal database or upstream details.
            raise HTTPException(status_code=503, detail="Could not safely register generation") from exc

        return {
            "id": result["id"],
            "status": result.get("status", "generating"),
            "language": request.language,
            "profile_id": request.profile_id,
        }

    @secured.get("/{generation_id}")
    async def generation_status(
        generation_id: str,
        user: VerifiedIdentity = Depends(identity),
    ):
        if not ownership.owns_generation(generation_id, user.subject):
            raise HTTPException(status_code=404, detail="Generation not found")
        try:
            status = await VoiceboxClient(settings).get_generation_status(generation_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid generation ID") from exc
        except VoiceboxUpstreamError as exc:
            raise HTTPException(status_code=502, detail="Voicebox status unavailable") from exc
        return status


    @secured.get("/{generation_id}/audio")
    async def generation_audio(
        generation_id: str,
        user: VerifiedIdentity = Depends(identity),
    ):
        if not ownership.owns_generation(generation_id, user.subject):
            raise HTTPException(status_code=404, detail="Generation not found")
        try:
            upstream_client, upstream_response = await VoiceboxClient(settings).open_generation_audio(
                generation_id
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid generation ID") from exc
        except VoiceboxUpstreamError as exc:
            raise HTTPException(status_code=404, detail="Audio is not available") from exc

        async def audio_stream():
            try:
                async for chunk in upstream_response.aiter_bytes():
                    if chunk:
                        yield chunk
            finally:
                await upstream_response.aclose()
                await upstream_client.aclose()

        media_type = upstream_response.headers.get("content-type", "application/octet-stream")
        return StreamingResponse(
            audio_stream(),
            media_type=media_type,
            headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
        )

    return secured
