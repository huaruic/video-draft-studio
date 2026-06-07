import shlex
import subprocess
from functools import lru_cache
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from backend.app.config import Settings
from backend.app.schemas import LanguageMode


class ASRProvider(ABC):
    @abstractmethod
    def transcribe(self, audio_path: Path, language_mode: LanguageMode, glossary: str) -> str:
        raise NotImplementedError


class MockASRProvider(ASRProvider):
    def transcribe(self, audio_path: Path, language_mode: LanguageMode, glossary: str) -> str:
        language_note = {
            LanguageMode.zh: "中文为主，保留英文术语",
            LanguageMode.en: "English first",
            LanguageMode.auto: "自动检测语言",
        }[language_mode]
        terms = f"。术语表：{glossary}" if glossary else ""
        return (
            f"这是来自 {audio_path.name} 的开发模式转录结果。"
            f"当前语言策略是{language_note}{terms}。"
            "内容运营需要把视频快速整理成可发布文章，同时保留关键英文术语 ASR、LLM 和 workflow。"
        )


class QwenCommandASRProvider(ASRProvider):
    def __init__(self, command_template: str) -> None:
        self.command_template = command_template

    def transcribe(self, audio_path: Path, language_mode: LanguageMode, glossary: str) -> str:
        if not self.command_template:
            raise RuntimeError("QWEN_ASR_COMMAND is required for qwen ASR provider")
        output_path = audio_path.with_suffix(".qwen.txt")
        command = self.command_template.format(
            audio=shlex.quote(str(audio_path)),
            output=shlex.quote(str(output_path)),
            language=language_mode.value,
            glossary=shlex.quote(glossary),
        )
        completed = subprocess.run(command, shell=True, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or "Qwen ASR command failed")
        if output_path.exists():
            return output_path.read_text(encoding="utf-8").strip()
        if completed.stdout.strip():
            return completed.stdout.strip()
        raise RuntimeError("Qwen ASR command produced no transcript")


class QwenLocalASRProvider(ASRProvider):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def transcribe(self, audio_path: Path, language_mode: LanguageMode, glossary: str) -> str:
        model = _load_qwen_model(
            self.settings.qwen_asr_model,
            self.settings.qwen_asr_device,
            self.settings.qwen_asr_dtype,
            self.settings.qwen_asr_max_new_tokens,
        )
        results = model.transcribe(
            audio=str(audio_path),
            language=_qwen_language(language_mode),
            context=glossary or "",
            return_time_stamps=False,
        )
        if not results:
            raise RuntimeError("Qwen ASR produced no result")
        text = getattr(results[0], "text", "")
        if not text:
            raise RuntimeError("Qwen ASR result did not include text")
        return text.strip()


class FasterWhisperProvider(ASRProvider):
    def __init__(self, model: str) -> None:
        self.model = model

    def transcribe(self, audio_path: Path, language_mode: LanguageMode, glossary: str) -> str:
        output_dir = audio_path.parent / "whisper"
        output_dir.mkdir(exist_ok=True)
        command = [
            "whisper",
            str(audio_path),
            "--model",
            self.model,
            "--output_dir",
            str(output_dir),
            "--output_format",
            "txt",
            "--verbose",
            "False",
        ]
        if language_mode != LanguageMode.auto:
            command.extend(["--language", language_mode.value])
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or "faster-whisper transcription failed")
        transcript_path = output_dir / f"{audio_path.stem}.txt"
        if not transcript_path.exists():
            raise RuntimeError("faster-whisper produced no transcript file")
        return transcript_path.read_text(encoding="utf-8").strip()


def get_asr_provider(name: str, settings: Settings) -> ASRProvider:
    if name == "mock":
        return MockASRProvider()
    if name == "qwen":
        return QwenLocalASRProvider(settings)
    if name == "qwen_command":
        return QwenCommandASRProvider(settings.qwen_asr_command)
    if name == "faster_whisper":
        return FasterWhisperProvider(settings.whisper_model)
    raise ValueError(f"Unsupported ASR provider: {name}")


def _qwen_language(language_mode: LanguageMode) -> str | None:
    if language_mode == LanguageMode.zh:
        return "Chinese"
    if language_mode == LanguageMode.en:
        return "English"
    return None


@lru_cache(maxsize=2)
def _load_qwen_model(
    model_name: str,
    device: str,
    dtype_name: str,
    max_new_tokens: int,
) -> Any:
    try:
        import torch
        from qwen_asr import Qwen3ASRModel
    except ImportError as exc:
        raise RuntimeError(
            "Qwen ASR requires optional dependencies. Run: pip install -e '.[qwen]' "
            "or pip install -U qwen-asr"
        ) from exc

    dtype = _resolve_torch_dtype(torch, dtype_name)
    device_map = _resolve_device(torch, device)
    return Qwen3ASRModel.from_pretrained(
        model_name,
        dtype=dtype,
        device_map=device_map,
        max_new_tokens=max_new_tokens,
    )


def _resolve_device(torch: Any, device: str) -> str:
    if device != "auto":
        return device
    if torch.cuda.is_available():
        return "cuda:0"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def _resolve_torch_dtype(torch: Any, dtype_name: str) -> Any:
    if dtype_name == "auto":
        if torch.cuda.is_available():
            return torch.bfloat16
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return torch.float16
        return torch.float32
    if dtype_name == "bfloat16":
        return torch.bfloat16
    if dtype_name == "float16":
        return torch.float16
    if dtype_name == "float32":
        return torch.float32
    raise ValueError(f"Unsupported Qwen ASR dtype: {dtype_name}")
