import json
import shutil
import subprocess
import types
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import app, get_settings
from backend.app.providers import asr, llm


class FakeTokenizer:
    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=True):
        return messages[-1]["content"]

    def __call__(self, values, return_tensors):
        return FakeInputs()

    def decode(self, generated_ids, skip_special_tokens=True):
        return json.dumps(
            {
                "title": "视频内容整理稿",
                "summary": "视频讲述了内容运营如何把视频整理成稿件。",
                "cleaned_transcript": "内容运营需要把视频整理成文章稿，并保留 Qwen 和 ASR 等术语。",
                "article": "# 视频内容整理稿\n\n内容运营需要把视频整理成文章稿。",
                "frame_script": "镜头 01：开场说明视频处理痛点。\n镜头 02：说明 ASR 和润色流程。",
            },
            ensure_ascii=False,
        )


class FakeInputs(dict):
    input_ids = [[101, 102]]

    def __init__(self):
        super().__init__({"input_ids": self.input_ids})

    def to(self, device):
        return self


class FakeTextModel:
    device = "cpu"

    def generate(self, **kwargs):
        return [[101, 102, 201, 202]]


def install_model_fakes(monkeypatch):
    asr._load_qwen_model.cache_clear()
    llm._load_text_model.cache_clear()

    class FakeASRModel:
        def transcribe(self, **kwargs):
            return [
                types.SimpleNamespace(
                    text="内容运营需要把视频整理成文章稿，并保留 Qwen 和 ASR 等术语。"
                )
            ]

    monkeypatch.setattr("backend.app.providers.asr._load_qwen_model", lambda *args: FakeASRModel())
    monkeypatch.setattr(
        "backend.app.providers.llm._load_text_model",
        lambda *args: (FakeTokenizer(), FakeTextModel()),
    )
    monkeypatch.setattr("backend.app.providers.llm._generate_text", fake_generate_text)


def fake_generate_text(tokenizer, model, prompt: str, max_new_tokens: int) -> str:
    if "20 字以内" in prompt:
        return "视频内容整理稿"
    if "80 中文字以内" in prompt:
        return "视频讲述了内容运营如何把视频整理成稿件。"
    if "忠实整理逐字稿" in prompt:
        return "内容运营需要把视频整理成文章稿，并保留 Qwen 和 ASR 等术语。"
    if "可发布文章稿" in prompt:
        return "# 视频内容整理稿\n\n内容运营需要把视频整理成文章稿。"
    if "逐帧稿/分镜稿" in prompt:
        return "镜头 01：开场说明视频处理痛点。\n镜头 02：说明 ASR 和润色流程。"
    raise AssertionError(prompt)


def test_create_job_with_qwen_pipeline(tmp_path, monkeypatch):
    settings = Settings(data_dir=tmp_path, asr_provider="qwen", llm_provider="qwen_instruct")
    app.dependency_overrides[get_settings] = lambda: settings
    install_model_fakes(monkeypatch)

    def fake_extract_audio(input_path: Path, output_path: Path) -> Path:
        output_path.write_bytes(b"fake wav")
        return output_path

    monkeypatch.setattr("backend.app.services.pipeline.extract_audio", fake_extract_audio)

    client = TestClient(app)
    response = client.post(
        "/api/jobs",
        files={"file": ("sample.mp4", b"fake video", "video/mp4")},
        data={"language_mode": "zh", "glossary": "Qwen, ASR"},
    )
    assert response.status_code == 200
    job_id = response.json()["id"]

    final_payload = None
    for _ in range(50):
        final_payload = client.get(f"/api/jobs/{job_id}").json()
        if final_payload["status"] in {"completed", "failed"}:
            break

    assert final_payload is not None
    assert final_payload["status"] == "completed"
    assert "ASR" in final_payload["result"]["transcript"]
    assert "视频内容整理稿" in final_payload["result"]["article"]
    assert "镜头 01" in final_payload["result"]["frame_script"]

    app.dependency_overrides.clear()


def test_export_requires_completed_result(tmp_path):
    settings = Settings(data_dir=tmp_path, asr_provider="qwen", llm_provider="qwen_instruct")
    app.dependency_overrides[get_settings] = lambda: settings
    client = TestClient(app)
    response = client.get("/api/jobs/missing/export/article.md")
    assert response.status_code == 404
    app.dependency_overrides.clear()


def test_audio_output_path_does_not_overwrite_source(tmp_path, monkeypatch):
    settings = Settings(data_dir=tmp_path, asr_provider="qwen", llm_provider="qwen_instruct")
    app.dependency_overrides[get_settings] = lambda: settings
    install_model_fakes(monkeypatch)
    seen_paths: dict[str, Path] = {}

    def fake_extract_audio(input_path: Path, output_path: Path) -> Path:
        seen_paths["input"] = input_path
        seen_paths["output"] = output_path
        output_path.write_bytes(b"fake wav")
        return output_path

    monkeypatch.setattr("backend.app.services.pipeline.extract_audio", fake_extract_audio)

    client = TestClient(app)
    response = client.post(
        "/api/jobs",
        files={"file": ("sample.wav", b"fake wav", "audio/wav")},
        data={"language_mode": "zh"},
    )
    assert response.status_code == 200
    job_id = response.json()["id"]
    for _ in range(50):
        payload = client.get(f"/api/jobs/{job_id}").json()
        if payload["status"] in {"completed", "failed"}:
            break

    assert seen_paths["input"].name == "sample.wav"
    assert seen_paths["output"].name == "audio.wav"
    assert seen_paths["input"] != seen_paths["output"]
    app.dependency_overrides.clear()


def test_video_upload_extracts_audio_and_returns_frame_script(tmp_path, monkeypatch):
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg is required for media acceptance")

    settings = Settings(data_dir=tmp_path / "jobs", asr_provider="qwen", llm_provider="qwen_instruct")
    app.dependency_overrides[get_settings] = lambda: settings
    install_model_fakes(monkeypatch)

    video_path = tmp_path / "fixture.mp4"
    completed = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=320x180:rate=10:duration=1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1",
            "-shortest",
            "-pix_fmt",
            "yuv420p",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr

    client = TestClient(app)
    with video_path.open("rb") as file:
        response = client.post(
            "/api/jobs",
            files={"file": ("fixture.mp4", file, "video/mp4")},
            data={"language_mode": "zh", "glossary": "Qwen, ASR"},
        )
    assert response.status_code == 200
    job_id = response.json()["id"]

    payload = None
    for _ in range(50):
        payload = client.get(f"/api/jobs/{job_id}").json()
        if payload["status"] in {"completed", "failed"}:
            break

    assert payload is not None
    assert payload["status"] == "completed"
    assert payload["result"]["frame_script"].startswith("镜头 01")
    assert (settings.data_dir / job_id / "audio.wav").exists()
    assert (settings.data_dir / job_id / "frame-script.md").exists()
    app.dependency_overrides.clear()
