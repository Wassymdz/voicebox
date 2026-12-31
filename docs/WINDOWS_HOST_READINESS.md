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

## Security caution

The OpenAI-compatible route accepts but ignores the `Authorization` header. It is not a security boundary. Do not expose the raw Voicebox API port to the public internet. The mobile bridge must authenticate users itself and call Voicebox only from the trusted host-side network.

The README notes that 0.7 tightened local API protection against DNS rebinding and cross-site requests, and specifically says reverse proxies, LAN hostnames, and Docker port mappings require reading the 0.7.0 changelog security section. Before deploying a tunnel or reverse proxy, inspect and follow that section; do not assume proxying is safe by default.

## Current decision

- Windows 11 target: confirmed by user.
- Phone: browser-only client; no app install or local setup.
- First host mode: CPU-compatible baseline, pending hardware inventory.
- GPU acceleration: undecided until the PC model is known.
- Languages: French, Arabic, English.
- Product priority: TTS.
- No Windows setup or audio test has been performed yet.
