# Voicebox Mobile Bridge — language and engine matrix

Source inspected: `app/src/lib/constants/languages.ts` and `backend/services/engine_capabilities.py` in the current repository.

## Source-declared language support

| Engine | French (fr) | Arabic (ar) | English (en) | Notes |
|---|---:|---:|---:|---|
| Qwen3-TTS (`qwen`) | Yes | No | Yes | Source lists 10 languages; Arabic is not included |
| Qwen CustomVoice | Yes | No | Yes | Preset speakers; Arabic is not included |
| Qwen VoiceDesign | Yes | No | Yes | Arabic is not included |
| Chatterbox Multilingual (`chatterbox`) | Yes | Yes | Yes | Source lists 23 languages |
| Chatterbox Turbo | No | No | Yes | English-only |
| TADA (`tada`) | Yes | Yes | Yes | Source lists 10 languages |
| Kokoro (`kokoro`) | Yes | No | Yes | Arabic is not included |
| LuxTTS (`luxtts`) | No | No | Yes | English-only |
| OmniVoice | Yes | Yes | Yes | Source language map includes all three |
| Zonos3 | Yes | Yes | Yes | Source language map includes all three |

This matrix reports language codes declared by the repository. It does not certify pronunciation quality, dialect coverage, model availability, Windows performance, or commercial-use rights for model weights.

## MVP recommendation

- Keep the user-facing language choices fixed to French, Arabic, and English.
- Use only engines whose source-declared language map includes the selected language.
- Candidate engines covering all three are Chatterbox Multilingual, TADA, OmniVoice, and Zonos3.
- Do not select one universal default engine until Windows hardware tests and listening evaluations are complete.
- Consider a per-language engine mapping after testing. Example candidate mapping: Chatterbox Multilingual for all three as a first test baseline, with alternatives evaluated separately.
- Verify each model's weight licence before any commercial deployment. The application code licence does not automatically grant the same rights to every model's weights.

## Important implementation detail

The OpenAI-compatible `POST /v1/audio/speech` route derives the generation language from the selected profile. The bridge must therefore map each language to a profile configured with the matching language, and it must reject a language/profile mismatch before sending the request.

## Validation checklist for Windows

- [ ] Check the actual installed engine list from `GET /v1/models` and engine capabilities endpoint.
- [ ] Confirm the selected model is available for the Windows backend.
- [ ] Create or configure a profile for each language.
- [ ] Test native-speaker samples in French, Modern Standard Arabic, and the intended Arabic dialect if relevant.
- [ ] Compare intelligibility, pronunciation, prosody, latency, memory use, and output quality.
- [ ] Record model weight licences and usage restrictions.
- [ ] Choose default engine only after results are reviewed.

No model has been downloaded or run as part of this source review.
