import sys
import types
from pathlib import Path

import pytest

from backend.app.config import Settings
from backend.app.providers import asr
from backend.app.providers.asr import QwenLocalASRProvider
from backend.app.schemas import LanguageMode


def test_qwen_language_mapping():
    assert asr._qwen_language(LanguageMode.zh) == "Chinese"
    assert asr._qwen_language(LanguageMode.en) == "English"
    assert asr._qwen_language(LanguageMode.auto) is None


def test_qwen_provider_requires_optional_dependency(monkeypatch):
    asr._load_qwen_model.cache_clear()
    monkeypatch.setitem(sys.modules, "qwen_asr", None)
    provider = QwenLocalASRProvider(Settings())

    with pytest.raises(RuntimeError, match="pip install"):
        provider.transcribe(Path("sample.wav"), LanguageMode.zh, "")

    asr._load_qwen_model.cache_clear()


def test_qwen_provider_transcribes_with_fake_model(monkeypatch, tmp_path):
    asr._load_qwen_model.cache_clear()
    calls = {}

    class FakeModel:
        def transcribe(self, **kwargs):
            calls.update(kwargs)
            return [types.SimpleNamespace(text="你好 Qwen ASR")]

    class FakeQwen3ASRModel:
        @staticmethod
        def from_pretrained(*args, **kwargs):
            calls["from_pretrained"] = (args, kwargs)
            return FakeModel()

    fake_torch = types.SimpleNamespace(
        bfloat16="bfloat16",
        float16="float16",
        float32="float32",
        cuda=types.SimpleNamespace(is_available=lambda: False),
        backends=types.SimpleNamespace(mps=types.SimpleNamespace(is_available=lambda: False)),
    )
    fake_qwen = types.SimpleNamespace(Qwen3ASRModel=FakeQwen3ASRModel)
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(sys.modules, "qwen_asr", fake_qwen)

    audio_path = tmp_path / "audio.wav"
    audio_path.write_bytes(b"fake")
    provider = QwenLocalASRProvider(Settings(qwen_asr_model="Qwen/Qwen3-ASR-0.6B"))

    text = provider.transcribe(audio_path, LanguageMode.zh, "Qwen, ASR")

    assert text == "你好 Qwen ASR"
    assert calls["language"] == "Chinese"
    assert calls["context"] == "Qwen, ASR"
    assert calls["from_pretrained"][0] == ("Qwen/Qwen3-ASR-0.6B",)
    assert calls["from_pretrained"][1]["device_map"] == "cpu"
    asr._load_qwen_model.cache_clear()
