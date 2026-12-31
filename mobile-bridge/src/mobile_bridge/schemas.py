"""Request schemas for the narrow mobile bridge."""
from pydantic import BaseModel, Field


class GenerationCreate(BaseModel):
    profile_id: str = Field(min_length=1, max_length=255)
    language: str = Field(pattern="^(fr|ar|en)$")
    text: str = Field(min_length=1, max_length=10_000)
    engine: str | None = Field(default=None, pattern="^(qwen|qwen_custom_voice|qwen_voice_design|luxtts|chatterbox|chatterbox_turbo|tada|kokoro|omnivoice|zonos3)$")
    model_size: str | None = Field(default=None, pattern="^(1\\.7B|0\\.6B|1B|3B)$")


class GenerationCreated(BaseModel):
    id: str
    status: str
    language: str
    profile_id: str
