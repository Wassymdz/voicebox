import json
import httpx
import pytest

from mobile_bridge.settings import Settings
from mobile_bridge.voicebox_client import VoiceboxClient, VoiceboxUpstreamError


@pytest.mark.asyncio
async def test_list_profiles_uses_fixed_route():
    seen = []
    def handler(request):
        seen.append((request.method, request.url.path))
        return httpx.Response(200, json=[{"id": "p1", "language": "fr"}])
    client = VoiceboxClient(Settings(_env_file=None), transport=httpx.MockTransport(handler))
    assert await client.list_profiles() == [{"id": "p1", "language": "fr"}]
    assert seen == [("GET", "/profiles")]


@pytest.mark.asyncio
async def test_generation_requires_downloaded_model_and_limits_text():
    captured = {}
    def handler(request):
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"id": "gen-123", "status": "generating"})
    client = VoiceboxClient(Settings(_env_file=None), transport=httpx.MockTransport(handler))
    result = await client.create_generation(profile_id="p1", text="Bonjour", language="fr")
    assert result["id"] == "gen-123"
    assert captured["body"]["require_downloaded"] is True
    assert captured["body"]["language"] == "fr"


@pytest.mark.asyncio
async def test_generation_rejects_invalid_language_and_long_text():
    client = VoiceboxClient(Settings(_env_file=None), transport=httpx.MockTransport(
        lambda request: httpx.Response(500)
    ))
    with pytest.raises(ValueError):
        await client.create_generation(profile_id="p1", text="Hello", language="de")
    with pytest.raises(ValueError):
        await client.create_generation(profile_id="p1", text="x" * 10_001, language="en")


@pytest.mark.asyncio
async def test_upstream_redirect_is_rejected():
    client = VoiceboxClient(Settings(_env_file=None), transport=httpx.MockTransport(
        lambda request: httpx.Response(302, headers={"Location": "http://example.org"})
    ))
    with pytest.raises(VoiceboxUpstreamError):
        await client.list_profiles()


@pytest.mark.asyncio
async def test_upstream_error_does_not_leak_response_body():
    client = VoiceboxClient(Settings(_env_file=None), transport=httpx.MockTransport(
        lambda request: httpx.Response(500, text="internal detail")
    ))
    with pytest.raises(VoiceboxUpstreamError) as error:
        await client.list_profiles()
    assert "internal detail" not in str(error.value)

@pytest.mark.asyncio
async def test_generation_status_waits_for_terminal_event_and_sanitizes_error():
    body = (
        'data: {"id":"gen-123","status":"generating","duration":0}\\n\\n'
        'data: {"id":"gen-123","status":"failed","duration":0,"error":"private traceback"}\\n\\n'
    )
    client = VoiceboxClient(Settings(_env_file=None), transport=httpx.MockTransport(
        lambda request: httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})
    ))
    result = await client.get_generation_status("gen-123")
    assert result["status"] == "failed"
    assert result["error"] == "Generation failed"
    assert "private" not in str(result)
