"""Narrow asynchronous client for the local Voicebox API.

Only fixed, allowlisted operations are exposed. This is not a generic proxy.
"""
from typing import Any
from urllib.parse import urlsplit

import httpx

from .settings import Settings


class VoiceboxUpstreamError(RuntimeError):
    """Voicebox could not complete an allowlisted operation."""


class VoiceboxClient:
    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        parsed = urlsplit(settings.voicebox_base_url)
        if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "::1", "localhost"):
            raise ValueError("Voicebox client only permits loopback upstreams")
        self._base_url = settings.voicebox_base_url
        self._transport = transport

    async def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        # Callers cannot supply a path; only private methods below select routes.
        async with httpx.AsyncClient(
            base_url=self._base_url,
            transport=self._transport,
            timeout=httpx.Timeout(10.0, read=45.0),
            follow_redirects=False,
            trust_env=False,
        ) as client:
            try:
                response = await client.request(method, path, **kwargs)
            except httpx.HTTPError as exc:
                raise VoiceboxUpstreamError("Voicebox is unreachable") from exc
        if response.is_redirect:
            raise VoiceboxUpstreamError("Voicebox returned an unexpected redirect")
        if response.status_code >= 400:
            raise VoiceboxUpstreamError(
                f"Voicebox rejected the request (HTTP {response.status_code})"
            )
        return response

    async def list_profiles(self) -> list[dict[str, Any]]:
        response = await self._request("GET", "/profiles")
        try:
            payload = response.json()
        except ValueError as exc:
            raise VoiceboxUpstreamError("Voicebox returned invalid profile data") from exc
        if not isinstance(payload, list):
            raise VoiceboxUpstreamError("Voicebox returned an unexpected profile format")
        return [item for item in payload if isinstance(item, dict)]

    async def create_generation(
        self,
        *,
        profile_id: str,
        text: str,
        language: str,
        engine: str | None = None,
        model_size: str | None = None,
    ) -> dict[str, Any]:
        if not profile_id or len(profile_id) > 255:
            raise ValueError("Invalid profile ID")
        if language not in {"fr", "ar", "en"}:
            raise ValueError("Unsupported bridge language")
        if not isinstance(text, str) or not text.strip() or len(text) > 10_000:
            raise ValueError("Text must contain 1 to 10,000 characters")
        payload: dict[str, Any] = {
            "profile_id": profile_id,
            "text": text,
            "language": language,
            "require_downloaded": True,
        }
        if engine is not None:
            payload["engine"] = engine
        if model_size is not None:
            payload["model_size"] = model_size
        response = await self._request("POST", "/generate", json=payload)
        try:
            result = response.json()
        except ValueError as exc:
            raise VoiceboxUpstreamError("Voicebox returned invalid generation data") from exc
        if not isinstance(result, dict) or not isinstance(result.get("id"), str):
            raise VoiceboxUpstreamError("Voicebox returned an unexpected generation response")
        return result

    async def generation_status_stream(self, generation_id: str) -> httpx.Response:
        """Fetch the upstream SSE response; caller must close the returned response."""
        if not generation_id or len(generation_id) > 64 or not all(
            c.isalnum() or c in "-_" for c in generation_id
        ):
            raise ValueError("Invalid generation ID")
        # Streaming helper is intentionally not exposed as a browser route.
        client = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=httpx.Timeout(10.0, read=300.0),
            follow_redirects=False,
            trust_env=False,
        )
        request = client.build_request("GET", f"/generate/{generation_id}/status")
        try:
            response = await client.send(request, stream=True)
            if response.is_redirect or response.status_code >= 400:
                await response.aclose()
                await client.aclose()
                raise VoiceboxUpstreamError("Voicebox status request failed")
            response.extensions["bridge_client"] = client
            return response
        except Exception:
            await client.aclose()
            raise

    async def get_generation_status(self, generation_id: str) -> dict[str, Any]:
        if not generation_id or len(generation_id) > 64 or not all(
            c.isalnum() or c in "-_" for c in generation_id
        ):
            raise ValueError("Invalid generation ID")
        async with httpx.AsyncClient(
            base_url=self._base_url,
            timeout=httpx.Timeout(10.0, read=15.0),
            follow_redirects=False,
            trust_env=False,
        ) as client:
            try:
                async with client.stream("GET", f"/generate/{generation_id}/status") as response:
                    if response.is_redirect or response.status_code >= 400:
                        raise VoiceboxUpstreamError("Voicebox status request failed")
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            import json
                            try:
                                payload = json.loads(line[6:])
                            except ValueError as exc:
                                raise VoiceboxUpstreamError("Voicebox returned invalid status data") from exc
                            if not isinstance(payload, dict):
                                raise VoiceboxUpstreamError("Voicebox returned unexpected status data")
                            return {
                                "id": payload.get("id", generation_id),
                                "status": payload.get("status", "unknown"),
                                "duration": payload.get("duration"),
                                "error": payload.get("error"),
                            }
            except httpx.HTTPError as exc:
                raise VoiceboxUpstreamError("Voicebox status service is unreachable") from exc
        raise VoiceboxUpstreamError("Voicebox returned no generation status")

    async def open_generation_audio(self, generation_id: str) -> tuple[httpx.AsyncClient, httpx.Response]:
        if not generation_id or len(generation_id) > 64 or not all(c.isalnum() or c in '-_' for c in generation_id):
            raise ValueError('Invalid generation ID')
        client = httpx.AsyncClient(base_url=self._base_url, timeout=httpx.Timeout(10.0, read=120.0), follow_redirects=False, trust_env=False)
        try:
            request = client.build_request('GET', f'/audio/{generation_id}')
            response = await client.send(request, stream=True)
            if response.is_redirect or response.status_code >= 400:
                await response.aclose()
                await client.aclose()
                raise VoiceboxUpstreamError('Voicebox audio is not available')
            content_type = response.headers.get('content-type', 'application/octet-stream')
            if not content_type.startswith('audio/') and content_type != 'application/octet-stream':
                await response.aclose()
                await client.aclose()
                raise VoiceboxUpstreamError('Voicebox returned an unexpected audio type')
            return client, response
        except Exception:
            await client.aclose()
            raise
