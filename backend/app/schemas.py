from enum import StrEnum

from pydantic import BaseModel


class JobStatus(StrEnum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class LanguageMode(StrEnum):
    zh = "zh"
    en = "en"
    auto = "auto"


class JobCreateOptions(BaseModel):
    language_mode: LanguageMode = LanguageMode.zh
    asr_provider: str | None = None
    llm_provider: str | None = None
    glossary: str = ""
    output_style: str = "platform_article"


class DraftResult(BaseModel):
    title: str
    summary: str
    transcript: str
    cleaned_transcript: str
    article: str
    frame_script: str


class JobRecord(BaseModel):
    id: str
    filename: str
    status: JobStatus
    progress: int
    step: str
    language_mode: LanguageMode
    asr_provider: str
    llm_provider: str
    error: str | None = None
    result: DraftResult | None = None
    created_at: str
    updated_at: str
