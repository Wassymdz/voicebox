# Voicebox Mobile Bridge — API contract notes

This document records source-verified API behavior for the planned Android-browser-to-Windows-11 TTS bridge. It is documentation only; no application code or runtime configuration is changed.

## Verified TTS endpoint

Source: `backend/routes/openai_compat.py` in this repository.

### `POST /v1/audio/speech`

JSON request fields validated by `SpeechRequest`:

| Field | Type | Behavior |
|---|---|---|
| `model` | string, required | Voicebox engine/model ID or supported OpenAI aliases |
| `input` | string, required | 1–10,000 characters |
| `voice` | string, optional | Voice profile name/ID or built-in preset voice |
| `response_format` | string | Default `wav`; supports server-available wav/mp3/flac/opus/pcm/aac |
| `speed` | number | 0.25–4.0, default 1.0 |
| `instructions` | string, optional | Forwarded to engines that support it |

The response is the generated audio bytes with a media type and attachment filename. It is not a JSON generation object.

Other useful endpoints documented in the repository README and route module:

- `GET /v1/models` — list accepted model IDs.
- `GET /v1/audio/voices` — list saved and built-in voices.
- `POST /generate` — Voicebox-native generation endpoint.
- `GET /audio/{generation_id}` — serve audio for a native generation.

## Important language behavior

The OpenAI-compatible speech route resolves the selected voice/profile, then passes the profile's stored language to the TTS engine. The request schema shown in this route does not expose a `language` field.

Therefore the mobile bridge must not assume that sending `language: "fr"`, `"ar"`, or `"en"` to `/v1/audio/speech` changes the language. The first implementation should use a correctly configured voice profile per language, or use the native `/generate` route after verifying its request schema. The bridge should map the language selector to a compatible profile and engine.

## Engine and model selection

The `model` field accepts engine/model identifiers and OpenAI aliases. The aliases `tts-1`, `tts-1-hd`, and `gpt-4o-mini-tts` resolve to the engine configured on the chosen profile. For deterministic selection, the bridge should query `GET /v1/models` and present only supported choices.

The route checks model availability and returns a client error if the required model is not downloaded. Model downloads should be performed by an administrator on the Windows host, not triggered by anonymous mobile requests.

## Security requirements for remote access

The route module's own documentation states that the OpenAI-compatible `Authorization` header is accepted and ignored by Voicebox. It is therefore **not authentication**.

Consequently:

1. Never expose the Voicebox port directly to the public internet.
2. Place an authenticated bridge or private network tunnel in front of Voicebox.
3. Keep credentials server-side; never embed them in mobile frontend JavaScript.
4. Enforce authentication, origin checks, request limits, timeouts, and per-user rate limits at the bridge.
5. Restrict the bridge to the TTS routes required by the MVP.
6. Do not rely on a CORS policy as authentication.

## Proposed mobile MVP request flow

1. User chooses FR, AR, or EN in the mobile page.
2. Bridge maps the language to an administrator-configured Voicebox profile and a tested engine.
3. Browser sends text, selected language, and output format to the authenticated bridge.
4. Bridge validates text length and allowed language/profile mapping.
5. Bridge calls Voicebox `POST /v1/audio/speech` with `model`, `voice`, `input`, and `response_format`.
6. Bridge streams the audio response to the authenticated browser.
7. Browser plays the audio and may offer a user-initiated save/share action.

## Validation still required on the Windows host

- Confirm the chosen engine's actual support and pronunciation quality for French, Arabic, and English.
- Create/test one suitable profile per language if profile language is the route's language source.
- Confirm the selected model IDs from the live `GET /v1/models` response.
- Confirm actual audio formats available on the Windows build.
- Test long text, Arabic RTL display, mixed Arabic/Latin text, timeouts, and concurrent requests.
- Verify the secure tunnel/reverse proxy configuration before remote access.

## Current status

API shape and language/profile behavior above are source-inspected. No Windows host is connected, no TTS model has been downloaded, and no generated audio has been tested. The mobile bridge itself has not yet been implemented.
