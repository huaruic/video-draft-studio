from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    data_dir: Path = Path("./data/jobs")
    asr_provider: str = "qwen"
    llm_provider: str = "qwen_instruct"
    whisper_model: str = "turbo"
    qwen_asr_model: str = "Qwen/Qwen3-ASR-0.6B"
    qwen_asr_device: str = "auto"
    qwen_asr_dtype: str = "auto"
    qwen_asr_max_new_tokens: int = 512
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = "ollama"
    llm_model: str = "Qwen/Qwen3-4B-Instruct-2507"
    llm_device: str = "auto"
    llm_dtype: str = "auto"
    llm_max_new_tokens: int = 1536

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    return settings
