# Voicebox Mobile Bridge — Windows host readiness

This is a source-based preparation note for the future Windows 11 host. It does not install software or change application code.

## Supported deployment paths described by the repository

The repository README describes:
- A Windows MSI installer.
- Windows support with CPU and CUDA installer variants.
- A source-build path using the repository's `just build-local` command for Windows CPU + CUDA binaries and the Tauri app.
- Python 3.12 as a source-build prerequisite.

The backend `pyproject.toml` currently declares Python `>=3.12,<3.13`. Do not choose Python 3.13 for a source setup unless the repository updates that constraint and validates the dependency stack.

## Recommended first setup path

Because the PC's exact CPU, RAM, and GPU are not yet known, do not commit to a CUDA or source-build path now.

Preferred order once the PC is available:

1. Identify Windows version, CPU, RAM, GPU model, and available disk space.
2. Start with the official Windows installer path matching the hardware (CPU first if GPU is unknown).
3. Confirm the local Voicebox service and API are healthy on the host.
4. Check live engine/model availability from the running instance.
5. Test a short French, Arabic, and English sample with compatible profiles.
6. Only then decide whether a CUDA backend is worthwhile and supported by that exact NVIDIA GPU/driver.
7. Keep model downloads and setup actions on the Windows host, not on the Android phone.

## CPU and GPU decision

- CPU mode is the safe baseline for initial connectivity and API validation; speech generation may be slower and model-dependent.
- NVIDIA CUDA may improve throughput, but must be matched to the actual GPU, driver, supported installer/backend and model memory needs.
- The repository's Docker Compose file is a CPU-oriented configuration with a container memory limit of 8 GB. It should not be treated as a guarantee that every model will run well within that limit.
- No minimum RAM/VRAM requirement can be responsibly promised from the source files inspected so far. Measure the selected engine on the actual PC.

## Native generation API contract

The native endpoint `POST /generate` accepts a JSON `GenerationRequest` with:
- `profile_id` (required)
- `text` (1–50,000 characters)
- `language` (including `fr`, `ar`, and `en`)
- `engine` (optional)
- `model_size` (optional)
- `instruct` (optional)
- `require_downloaded` (optional; use `true` for the bridge to avoid surprise model downloads)

The response is a generation record with an ID and status. Audio is retrieved separately through `GET /audio/{generation_id}`. The endpoint checks that the chosen engine supports the requested language and rejects incompatible combinations.

The OpenAI-compatible `POST /v1/audio/speech` route returns audio bytes directly, but takes the language from the selected voice profile rather than a request `language` field. Either API can be used; for an explicit per-request language field and strict engine checks, the native endpoint is a strong candidate for the bridge.

## Security: reverse proxy and remote browser access

The repository's `backend/utils/request_guard.py` implements both Host and Origin checks:

- By default, requests arriving on loopback must use a loopback Host name.
- Browser requests carrying an `Origin` header must match the app's local allowlist, the server's own origin, or an explicitly configured origin.
- `VOICEBOX_ALLOWED_HOSTS` adds accepted Host names.
- `VOICEBOX_CORS_ORIGINS` adds accepted browser origins.
- CORS alone is not authentication; the request guard exists partly because a simple cross-site POST can still execute even when the browser cannot read its response.

The changelog for 0.7 explicitly warns that reverse proxies, LAN hostnames and Docker port mappings need special attention. Therefore do not expose Voicebox directly or add broad wildcard Host/Origin allowances to make a tunnel work. The exact proxy/tunnel configuration must be tested against the request guard and the release's security guidance before any remote access is enabled.

The OpenAI-compatible route accepts but ignores the `Authorization` header. It is not a security boundary. The mobile bridge must authenticate users itself, enforce request limits, and call Voicebox only over a trusted host-side connection. Keep credentials server-side, never in browser JavaScript.

## Proposed secure topology

```
Android browser
    |
    | HTTPS + bridge login/session
    v
Authenticated bridge (Windows host or trusted private network)
    |
    | local trusted connection; strict Host/Origin allowlist
    v
Voicebox API bound to loopback
```

Prefer a private authenticated network/tunnel over a public unauthenticated port. The bridge should expose only the TTS operations needed by the MVP, validate FR/AR/EN profile mappings and text length, apply per-user rate limits, and stream generated audio back to the browser.

## Current decision

- Windows 11 target: confirmed by user.
- Phone: browser-only client; no app install or local setup.
- First host mode: CPU-compatible baseline, pending hardware inventory.
- GPU acceleration: undecided until the PC model is known.
- Languages: French, Arabic, English.
- Product priority: TTS.
- No Windows setup or audio test has been performed yet.
