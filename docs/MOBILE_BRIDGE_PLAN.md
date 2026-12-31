# Voicebox Mobile Bridge — preparation plan

Status: planning only. No application code, dependencies, models, or device files have been changed.

## Confirmed project baseline

- Repository: `Wassymdz/voicebox` (fork of `jamiepine/voicebox`)
- Desktop stack: Tauri (Rust), React/TypeScript, FastAPI (Python)
- Speech generation is exposed through REST, including an OpenAI-compatible endpoint:
  - `POST /v1/audio/speech`
  - `POST /generate`
- The local API documentation in the upstream README uses port `17493`.
- The README lists multiple TTS engines, including Qwen3-TTS, Chatterbox Multilingual, Kokoro, and others.
- The upstream project documents Windows builds and a Windows CPU/CUDA build path.

## User requirements

- Control device: Android phone browser
- Compute host: Windows 11 PC
- Languages requested: French (`fr`), Arabic (`ar`), English (`en`)
- Priority: text-to-speech (TTS), not voice cloning
- Constraint: do not download or install anything on the Android phone; prepare remotely through GitHub only.

## Target architecture

```
Android browser
    |
    | HTTPS (authenticated)
    v
Mobile-friendly control page / bridge
    |
    | authenticated server-side request
    v
Windows 11 host running Voicebox
    |
    +-- Voicebox REST API (127.0.0.1:17493)
    +-- selected TTS engine(s)
    +-- generated audio returned to browser
```

The Windows host should keep Voicebox bound to localhost where possible. Do not expose port 17493 directly to the public internet. Remote access must use an authenticated HTTPS reverse proxy or private network tunnel, with origin restrictions, rate limits, and access controls. Do not put long-lived secrets in browser JavaScript or commit them to this repository.

## TTS engine evaluation plan

1. Evaluate **Chatterbox Multilingual** first for the requested three-language target. Confirm actual French, Arabic, and English support against the exact model/version documentation and run native-speaker quality tests.
2. Evaluate **Qwen3-TTS** as a second candidate for naturalness and delivery control. Confirm language coverage and Windows hardware requirements before selecting a model.
3. Evaluate **Kokoro** as a lightweight alternative only for languages it explicitly supports; do not assume Arabic support.
4. Keep engine selection configurable. Do not claim all engines support all three languages.

## Mobile bridge MVP

- Responsive web interface: language selector (FR / AR / EN), text input, engine selector, generate button, audio playback, download/share audio.
- Backend proxy: validates input, authenticates the user, forwards requests to Voicebox, returns audio.
- Initial scope: TTS only. No voice cloning, microphone capture, transcription, or agent/MCP features in MVP.
- Arabic UI text should support RTL direction; generated Arabic audio must be checked separately for pronunciation and dialect.
- Add request size limits, generation timeout, per-user rate limits, and safe error messages.

## Implementation phases

### Phase 0 — documentation and compatibility (current)
- [x] Confirm fork and inspect README, package manifest, requirements, and Docker Compose.
- [x] Confirm REST and OpenAI-compatible TTS endpoints from repository README.
- [ ] Inspect exact API request schema, response format, CORS/origin handling, and auth/security behavior in backend source.
- [ ] Confirm Windows 11 CPU/GPU requirements and supported Python version from current docs.

### Phase 1 — Windows host setup (later, on Windows PC)
- [ ] Select CPU or NVIDIA CUDA build based on actual hardware.
- [ ] Install Voicebox using the official Windows release or documented source build.
- [ ] Test local TTS through `127.0.0.1:17493`.
- [ ] Test French, Arabic, and English with the selected engine(s).

### Phase 2 — secure remote access
- [ ] Choose private tunnel or authenticated HTTPS reverse proxy.
- [ ] Keep Voicebox API private; expose only the bridge.
- [ ] Verify authentication, origin checks, rate limits, and audio response handling.

### Phase 3 — mobile bridge
- [ ] Add responsive FR/AR/EN interface.
- [ ] Add secure backend proxy and audio playback.
- [ ] Test Android browser compatibility without installing a native app.

### Phase 4 — integration
- [ ] Document stable API contract for STUDIO AI PRO and Telegram bot integrations.
- [ ] Add optional integration only after the standalone bridge is secure and tested.

## Important constraints and open questions

- Windows PC GPU model and available RAM are not yet known; performance and model choice cannot be finalized.
- The language list is a product requirement, not proof that every engine supports every language.
- Voicebox is local-first desktop software; this plan does not make the desktop application itself an Android app.
- This document is a preparation plan only. No source code or runtime configuration has been changed.
