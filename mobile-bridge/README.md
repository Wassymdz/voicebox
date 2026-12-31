# Voicebox Mobile Bridge

This directory contains an isolated authenticated bridge for a future Windows 11 Voicebox host. Its HTTP routes are implemented, but deployment and the real identity gateway are not yet configured or approved.

## Current safety boundary

- The bridge binds to loopback by default.
- The configured Voicebox upstream is restricted to HTTP on loopback port 17493.
- Profile listing, generation submission, generation status and audio streaming routes require a verified RS256 bearer identity.
- Generation IDs are bound to their creating subject in a local SQLite ownership database.
- Generation attempts are rate-limited per subject.
- No browser authentication bypass or shared frontend token is provided.
- Do not expose this service through a public tunnel at this stage.

## Requirements

Python 3.12.x is required, matching the Voicebox backend's declared Python range.

## Local development on the future Windows host

1. Create a virtual environment in this directory.
2. Install the project and test extras: `pip install -e ".[test]"`.
3. Copy `.env.example` to `.env` and review every value.
4. Start the shell with `uvicorn mobile_bridge.app:app --app-dir src --host 127.0.0.1 --port 8765`.
5. Check `http://127.0.0.1:8765/health`.

Do not run these commands on the Android phone. They are documentation for the
later Windows 11 host.

## Tests

Run `pytest` from this directory after installing the test extra.

## Allowlisted Voicebox client

`src/mobile_bridge/voicebox_client.py` contains a narrow internal client
for reading profiles, submitting TTS jobs, checking status and streaming audio. It rejects redirects, disables
environment proxy inheritance, validates language and text length, and always
sets `require_downloaded: true` for generation requests.

The client is now used by authenticated profile and generation routes. A separate
SQLite ownership table records which verified subject created each upstream job;
status lookups require the same subject. Audio delivery is streamed through an authenticated, ownership-checked route. The browser never receives the upstream Voicebox URL. Generation attempts are rate-limited per identity (5 per minute and 50 per day by default).
The bridge still does not expose a generic proxy.

## Identity verification core

A strict RS256 JWT verifier is now present in `src/mobile_bridge/identity.py`.
It requires a configured issuer, audience and PEM public key, and validates
signature, issuer, audience, expiry, issued-at time and subject. Production
configuration fails closed if any of these values is missing.

This is a reusable verification core, not a complete gateway integration:
- no gateway has been selected;
- the HTTP routes invoke the verifier, but no real provider has been connected or validated;
- no JWKS discovery or key rotation is implemented;
- no general multi-user account database exists. A strict subject allowlist is required by the verifier; the bridge stores generation ownership in a separate SQLite database.

Do not populate these settings with guessed values. The chosen gateway must
document its token format and key rotation process before integration.

## Next implementation gate

Before exposing the bridge remotely, select an identity-aware gateway and document the signed identity assertion format, issuer, audience, signature verification and key rotation. Until then, keep it bound to loopback and do not expose it through a public tunnel.
