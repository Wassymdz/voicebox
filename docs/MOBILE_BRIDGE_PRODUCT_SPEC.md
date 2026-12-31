# Mobile Bridge — Product & Technical Specification

Status: specification only; not implemented.
Repository: Wassymdz/voicebox
Target: Android browser as client, Windows 11 as the Voicebox host.
User requirements: French, Arabic and English; text-to-speech first; no installation or configuration on the Android phone.

## 1. Product objective

Provide a secure, responsive web application that lets an authenticated user submit text from an Android phone, choose French, Arabic or English, select a compatible Voicebox voice/profile, generate speech on the Windows 11 host, listen to the result and download the audio.

The phone is a remote control and playback client. Model inference and model files remain on the Windows host.

## 2. Existing repository findings

- The repository contains a React web entry point at `web/src/main.tsx`. It mounts the existing `app/src/App` and shared application styles.
- The existing API client at `app/src/lib/api/client.ts` targets a configurable Voicebox server URL and exposes many desktop-oriented API operations.
- Existing UI translations include English and French, but Arabic is not currently listed in `app/src/i18n/index.ts`.
- Voicebox native `POST /generate` accepts an explicit `language` field and a `profile_id`; the response is a generation record. Generated audio is retrieved separately through `GET /audio/{generation_id}`.
- The OpenAI-compatible speech endpoint does not expose a request-level language field in its request schema; language is associated with the selected profile. The bridge should therefore use the native generation API for explicit language selection.
- The current web entry point is not, by itself, evidence of a dedicated mobile-first experience.

## 3. User experience

### 3.1 Main screen

Mobile-first layout with:
- Header: product name, connection status and account menu.
- Language selector: Français, العربية, English.
- Voice/profile selector filtered to profiles compatible with the selected language.
- Large text editor with character counter.
- Generate button with disabled/loading states.
- Result player with play/pause, seek, duration and download.
- Recent generations list, with status and date.
- Clear error messages for disconnected host, unsupported language/voice, model not ready and generation failure.

### 3.2 Mobile behavior

- Designed for narrow Android screens first; responsive on tablet and desktop.
- Touch targets should be comfortably sized; no hover-only actions.
- Preserve the text draft when a request fails or the connection is interrupted.
- Prevent accidental duplicate submissions while a generation is pending.
- Show a clear progress state without pretending that generation is complete.
- Audio playback must use standard browser audio capabilities and support the returned media type.

### 3.3 Arabic and right-to-left

- Interface locale and spoken-text language are separate settings.
- Arabic UI uses RTL direction and right-aligned layout where appropriate.
- Text editor supports Arabic shaping and mixed Arabic/French/English text.
- Voice/profile filtering must use the selected speech language, not the UI locale.
- Initial Arabic dialect selection remains open; do not label a voice as Algerian, Modern Standard Arabic or another dialect unless the chosen model/profile actually supports it.

## 4. Architecture

```text
Android browser
    |
    | HTTPS — authenticated session
    v
Mobile Bridge web application
    |
    | authenticated server-side request
    v
Bridge API on Windows 11
    |
    | loopback-only request
    v
Voicebox API (127.0.0.1:17493)
    |
    v
TTS engine + local model files
    |
    v
Audio result -> Bridge -> Android browser
```

The browser must never call the Voicebox host directly through an exposed public port. The bridge is the only public-facing component and must keep Voicebox local.

## 5. Bridge API contract (proposed)

These are new bridge routes, not existing Voicebox routes.

### GET /api/session
Returns authenticated session state and basic user capabilities.

### GET /api/health
Returns bridge status and Voicebox reachability. Do not expose filesystem paths, secrets or detailed internal diagnostics.

### GET /api/languages
Returns supported UI and speech languages. Initial speech codes: `fr`, `ar`, `en`.

### GET /api/voices?language=fr
Returns only profiles/voices confirmed compatible with the requested language. Each item should include a stable ID, display name, engine label and supported language code.

### POST /api/generations
Request:
```json
{
  "text": "Text to synthesize",
  "language": "fr",
  "profile_id": "profile-id",
  "speed": 1.0
}
```
Validation:
- authenticated session required;
- language must be one of the configured supported codes;
- text must be non-empty and within the configured maximum;
- profile must exist and support the selected language;
- speed must be within the bridge's documented range;
- no client-supplied filesystem paths, arbitrary URLs, engine command lines or model download instructions.

The bridge maps this request to Voicebox native `POST /generate`, including `profile_id`, `text`, `language` and validated settings. Set `require_downloaded: true` so a mobile request cannot trigger an unexpected model download.

### GET /api/generations/{id}
Returns safe generation metadata and status.

### GET /api/generations/{id}/audio
Streams the generated audio with the correct content type and safe download headers. Authorize ownership before returning audio.

### DELETE /api/generations/{id}
Optional later feature. Deletion must be scoped to the authenticated user's own bridge history and must not delete shared Voicebox data unless that behavior is explicitly designed and confirmed.

## 6. Authentication and network security

Mandatory before remote use:
- HTTPS only.
- Strong login/session mechanism; secure, HttpOnly, SameSite cookies preferred for browser sessions.
- CSRF protection for state-changing requests when cookie authentication is used.
- Rate limits for login and generation endpoints.
- Strict request-size and text-length limits.
- Per-user generation concurrency limits.
- No secrets in browser JavaScript, local storage, repository files or logs.
- Do not treat Voicebox's OpenAI-compatible Authorization header as authentication; the inspected route does not authenticate that header.
- Keep Voicebox bound to loopback. Do not expose port 17493 directly to the internet.
- Configure reverse proxy/tunnel Host and Origin handling narrowly. Do not use wildcard host or origin allowances as a workaround.
- Avoid logging submitted text or generated audio content by default.
- Provide logout and session revocation.

A private network tunnel or authenticated HTTPS reverse proxy may be selected later. The exact product is not fixed in this specification.

## 7. Data and history

MVP:
- Store generation metadata in the bridge's own database: user ID, generation ID, language, profile ID, created time, status and safe audio reference.
- Store audio on the Windows host in a controlled directory, not in the web root.
- Enforce retention and storage limits.
- Do not store passwords, API keys or full session tokens in generation records.
- Do not assume Voicebox history is a multi-user access-control boundary.

## 8. Error handling

The UI should distinguish:
- Bridge unavailable.
- Voicebox unavailable.
- Session expired.
- Profile incompatible with selected language.
- Required model not installed.
- Generation rejected by validation.
- Generation failed.
- Audio unavailable or expired.
- Rate limit reached.

Errors shown to users must be concise and must not expose stack traces, internal paths, tokens or secrets.

## 9. MVP scope

Included:
1. Secure sign-in and connection status.
2. French, Arabic and English UI support.
3. Language-aware voice/profile selection.
4. Text-to-speech generation.
5. Audio playback and download.
6. Basic recent-generation history.
7. Mobile-first responsive interface.
8. Safe bridge-to-Voicebox communication.

Not included in MVP:
- Voice cloning or voice training.
- Uploading reference voice samples from the phone.
- Public multi-user registration.
- Payments or quotas for external customers.
- Automatic model downloads.
- Public API keys for third parties.
- Audio editing, dubbing or transcription.

## 10. Acceptance criteria

- A user can open the web app on Android without installing an app.
- A user can switch between French, Arabic and English UI modes.
- Arabic UI is RTL and mixed-script text remains usable.
- A user can generate speech only with a profile confirmed compatible with the chosen speech language.
- The bridge refuses unsupported languages and profiles before forwarding the request.
- A generation request cannot cause an automatic model download.
- Audio is playable and downloadable from the authenticated session.
- An unauthenticated user cannot list profiles, create generations or retrieve audio.
- Voicebox port 17493 is not publicly exposed.
- No secret is embedded in the frontend bundle or committed to Git.
- The phone can disconnect without corrupting the Windows host or losing the saved draft.

## 11. Implementation sequence

Phase A — Bridge foundation:
- Choose the Windows bridge runtime and deployment approach.
- Implement authentication, session handling, health checks and strict proxying to loopback Voicebox.
- Add automated tests for auth, CSRF, validation, rate limiting and access control.

Phase B — TTS workflow:
- Implement language/profile discovery and compatibility filtering.
- Implement generation, status polling and authenticated audio streaming.
- Add failure recovery and safe logging.

Phase C — Mobile interface:
- Build the dedicated mobile-first React experience.
- Add French and English translations and Arabic RTL.
- Add accessible controls, audio playback and history.

Phase D — Windows integration and verification:
- Install and validate Voicebox on the Windows 11 host.
- Test each chosen engine/profile on real French, Arabic and English samples.
- Verify performance and resource use on the actual hardware.
- Test the selected HTTPS/private-network access method from Android.

## 12. Open decisions

- Windows host hardware and GPU/VRAM are not yet known.
- The preferred Arabic variety/dialect is not yet specified.
- The bridge deployment choice (local service plus tunnel, or reverse proxy) is not yet selected.
- Engine choice must follow real audio-quality and hardware tests; Chatterbox Multilingual, TADA and OmniVoice are candidates, not yet validated defaults.
- Retention duration and whether generation history is single-user or multi-user remain to be decided.

## 13. Current implementation status

This document is a design specification only. No bridge source code, frontend screen, authentication system, Windows service, tunnel, model or audio generation has been implemented or tested by this commit.
