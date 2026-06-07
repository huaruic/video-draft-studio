import shlex
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path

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
        return QwenCommandASRProvider(settings.qwen_asr_command)
    if name == "faster_whisper":
        return FasterWhisperProvider(settings.whisper_model)
    raise ValueError(f"Unsupported ASR provider: {name}")
