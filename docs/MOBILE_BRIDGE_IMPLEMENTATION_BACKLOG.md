# Mobile Bridge — Implementation Backlog and Integration Notes

Status: engineering backlog; no runtime code is implemented by this document.
Repository: Wassymdz/voicebox

## 1. Confirmed integration behavior

The current Voicebox source confirms:

- Native TTS generation is exposed by `POST /generate` in `backend/routes/generations.py`.
- The request model is `GenerationRequest` in `backend/models.py`. It includes `profile_id`, `text`, `language`, optional `engine`, optional model settings and `require_downloaded`.
- Generation is asynchronous. The route creates a generation record with a status such as `generating` and returns the generation response before audio is necessarily ready.
- Status is exposed by `GET /generate/{generation_id}/status`, an SSE stream.
- Audio is served by `GET /audio/{generation_id}` in `backend/routes/audio.py`.
- Profiles are listed by `GET /profiles` in `backend/routes/profiles.py`.
- Voicebox's own API is a broad single-user/local application API. Its generation and audio endpoints do not implement the per-user ownership model required by a public multi-user bridge.

The bridge must not expose Voicebox's broad API directly to a remote browser.

## 2. Narrow bridge-to-Voicebox adapter

The adapter should call only these allowlisted upstream routes:

| Bridge operation | Voicebox upstream | Purpose |
|---|---|---|
| Read profiles | `GET /profiles` | Read profile IDs, names and language |
| Create generation | `POST /generate` | Submit validated TTS job |
| Read job state | `GET /generate/{id}/status` | Follow asynchronous completion |
| Read audio | `GET /audio/{id}` | Stream audio after completion |

Do not proxy arbitrary paths, methods, headers or query strings.

### Generation mapping

Bridge request fields:
- `text`: non-empty string, maximum 10,000 characters for the initial mobile product limit.
- `language`: allowlist `fr`, `ar`, `en`.
- `profile_id`: ID returned by the bridge's profile listing.
- `speed`: optional; only forward if the selected Voicebox generation API and chosen engine support it. Otherwise omit it rather than silently pretending it is applied.

Upstream request:
- `profile_id`
- `text`
- `language`
- `require_downloaded: true`
- only engine/model fields that the bridge has explicitly validated and enabled.

The bridge must verify that the selected profile's stored language equals the requested language before submitting the job. It must not infer voice capability from the profile's display name.

### Asynchronous lifecycle

1. Authenticate and validate the user request.
2. Verify profile and language compatibility.
3. Submit `POST /generate`.
4. Store the returned upstream generation ID against the authenticated bridge user.
5. Poll the upstream SSE endpoint server-side or consume it with a bounded timeout.
6. Return only safe status values to the browser: queued/loading/generating/completed/failed.
7. Make audio available only after completion and only to the same authenticated bridge user.
8. Stream `GET /audio/{id}` through the bridge; never return a raw upstream URL to the browser.

If upstream SSE cannot be consumed reliably through the selected HTTP client, implement bounded polling against a documented status endpoint only after confirming that endpoint's exact response contract. Do not invent a status route.

## 3. Authentication boundary

The browser-facing bridge needs a real authentication boundary before any private data or generation operation.

Preferred initial deployment:
- Browser-facing HTTPS endpoint protected by a managed identity-aware access gateway (for example, Cloudflare Access) or a separately reviewed authentication service.
- Bridge service listens only on loopback on the Windows host.
- The gateway forwards authenticated requests through a narrowly configured tunnel.
- Bridge validates the gateway's signed identity assertion using a server-side secret/public key and a strict issuer/audience/expiry policy. Never trust a user ID supplied as an ordinary request header.
- If the gateway cannot provide a verifiable identity assertion to the bridge, do not enable generation routes.

Do not implement:
- a shared bearer token embedded in browser JavaScript;
- a password stored in plaintext;
- authentication based only on CORS or Origin;
- a public Voicebox port;
- a generic reverse proxy;
- wildcard Host/Origin exceptions;
- an unauthenticated "temporary" generation endpoint.

The gateway product and assertion format must be selected and documented before writing the identity-verification middleware.

## 4. Data ownership

Create a separate bridge database. Do not modify Voicebox's database schema for the bridge MVP.

Minimum tables:
- `bridge_users`: stable external subject ID, display label, created_at, disabled_at.
- `bridge_generations`: bridge ID, owner subject ID, Voicebox generation ID, language, profile ID, created_at, status, expires_at.
- `bridge_audit_events`: event type, subject ID, timestamp, outcome, minimal metadata; never store access tokens or full text.

Use unique constraints on upstream generation IDs and indexes on owner + created_at.

Audio authorization must first check the bridge database mapping and owner. A valid upstream generation ID alone is not authorization.

## 5. Proposed source layout

```text
mobile-bridge/
  README.md
  pyproject.toml
  .env.example
  src/mobile_bridge/
    __init__.py
    app.py
    settings.py
    identity.py
    voicebox_client.py
    schemas.py
    routes/
      health.py
      profiles.py
      generations.py
    storage/
      database.py
      repository.py
  tests/
    test_settings.py
    test_identity.py
    test_profiles.py
    test_generation_validation.py
    test_generation_ownership.py
    test_upstream_allowlist.py
```

This is a proposed layout, not a claim that these files already exist.

## 6. Implementation tasks and gates

### Gate 0 — deployment identity decision
- Select the browser access gateway.
- Document its signed identity assertion format, issuer, audience, key rotation and expiry.
- Verify that the Android browser can complete sign-in without installing a companion app.
- Do not proceed to remote generation until this is verified.

### Gate 1 — local service skeleton
- Add typed settings and fail-closed startup validation.
- Require an explicit upstream base URL equal to a loopback address.
- Reject non-loopback upstream addresses.
- Add health endpoint that reports only `bridge_ready` and `voicebox_reachable`.
- Add request ID and redacted structured logs.
- Add unit tests for invalid/missing configuration.

### Gate 2 — verified identity
- Validate signed gateway assertions server-side.
- Reject missing, expired, wrong-issuer and wrong-audience assertions.
- Enforce disabled-user checks.
- Add tests for signature, expiry, issuer, audience and identity mapping.
- No local development bypass may be enabled in production mode.

### Gate 3 — read-only Voicebox integration
- Implement a fixed-origin HTTP client.
- Disable redirects and reject any upstream URL outside loopback.
- Add short connection timeout and bounded read timeout.
- Add profile listing with only required response fields.
- Filter supported speech languages and verify profile language.
- Test upstream error handling and malformed responses.

### Gate 4 — TTS generation
- Validate request size and text length.
- Enforce one active job per user initially.
- Submit `require_downloaded: true`.
- Persist ownership mapping before exposing generation ID to the browser.
- Consume the asynchronous status stream with cancellation and timeout handling.
- Add authenticated status and audio routes.
- Test cross-user access denial.

### Gate 5 — browser UI
- Build a separate mobile-first app surface.
- Add login state, language selector, profile selector, text editor, progress, player and download.
- Add Arabic RTL and keyboard/screen-reader accessibility.
- Never store gateway tokens in localStorage or frontend source.

### Gate 6 — remote security verification
- Verify TLS, gateway policy, identity assertion validation, Host/Origin restrictions and tunnel configuration.
- Confirm Voicebox remains reachable only through loopback from the bridge.
- Test unauthenticated, expired-session, forged-identity and cross-user requests.
- Verify no logs contain text, cookies, tokens or generated audio.

## 7. Definition of done

The mobile bridge is not ready for remote use until all of these are true:
- A browser user can authenticate through the chosen gateway.
- The bridge validates the gateway identity cryptographically.
- Voicebox is not exposed publicly.
- Only allowlisted upstream routes are callable.
- Profile language compatibility is enforced server-side.
- Missing models return a clear error without starting downloads.
- Generation status is tracked asynchronously.
- Audio retrieval is authenticated and ownership-checked.
- Automated tests pass on the target Windows environment.
- A real Android browser test succeeds over HTTPS.

## 8. Explicit non-claims

At this stage, no bridge server, login page, gateway, tunnel, database, React screen or test suite has been implemented. The source layout and tasks above are the implementation plan. The actual Voicebox routes and asynchronous generation behavior were inspected in the repository source.
